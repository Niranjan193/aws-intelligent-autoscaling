import boto3
import uuid
from datetime import datetime, timedelta, timezone
from statistics import mean
from botocore.exceptions import ClientError

# ==========================================
# AWS CLIENTS
# ==========================================

autoscaling = boto3.client("autoscaling")
cloudwatch = boto3.client("cloudwatch")
ec2 = boto3.client("ec2")
sns = boto3.client("sns")
dynamodb = boto3.resource("dynamodb")

lock_table = dynamodb.Table("AutoScaling-Lock")


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_TAG_KEY = "Project"
PROJECT_TAG_VALUE = "AutoScaling"

# Replace with your actual ALB dimension value when deploying
ALB_NAME = "app/YOUR-ALB-NAME/YOUR-ALB-ID"

# Replace with your actual SNS topic ARN when deploying
SNS_TOPIC_ARN = "arn:aws:sns:ap-southeast-2:YOUR_ACCOUNT_ID:autoscaling-alert"

LOCK_ID = "global-scaling-lock"
LOCK_DURATION_SECONDS = 240


# ==========================================
# SCALING CONFIGURATION
# ==========================================

CPU_SCALE_OUT = 70
CPU_SCALE_IN = 30

REQUESTS_SCALE_OUT = 100
REQUESTS_SCALE_IN = 30

LATENCY_SCALE_OUT = 1.0
LATENCY_SCALE_IN = 0.5

COOLDOWN_SECONDS = 300
INSTANCE_WARMUP_SECONDS = 180

DRY_RUN = True


# ==========================================
# COST CONFIGURATION
# ==========================================

INSTANCE_HOURLY_COST = 0.0132

HOURS_PER_DAY = 24
HOURS_PER_MONTH = 730


# ==========================================
# DYNAMODB LOCK
# ==========================================

def acquire_lock():

    owner = str(uuid.uuid4())

    now = int(datetime.now(timezone.utc).timestamp())
    expiry = now + LOCK_DURATION_SECONDS

    try:
        lock_table.put_item(
            Item={
                "LockID": LOCK_ID,
                "Owner": owner,
                "expires_at": expiry
            },
            ConditionExpression=(
                "attribute_not_exists(LockID) "
                "OR expires_at < :now"
            ),
            ExpressionAttributeValues={
                ":now": now
            }
        )

        print("DynamoDB lock acquired successfully.")
        return owner

    except ClientError as error:

        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            print("Another scaling execution is active.")
            return None

        raise


def release_lock(owner):

    if not owner:
        return

    try:
        lock_table.delete_item(
            Key={"LockID": LOCK_ID},
            ConditionExpression="#owner = :owner",
            ExpressionAttributeNames={
                "#owner": "Owner"
            },
            ExpressionAttributeValues={
                ":owner": owner
            }
        )

        print("DynamoDB lock released successfully.")

    except ClientError as error:

        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            print("Lock ownership changed. Not deleting another execution's lock.")
        else:
            print(f"Lock release failed: {error}")


# ==========================================
# SNS NOTIFICATION
# ==========================================

def send_notification(subject, message):

    try:
        sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=subject[:100],
            Message=message
        )

        print("SNS notification sent successfully.")

    except Exception as error:
        print(f"SNS notification failed: {error}")


# ==========================================
# COST ESTIMATION
# ==========================================

def calculate_ec2_cost(instance_count):

    hourly = instance_count * INSTANCE_HOURLY_COST
    daily = hourly * HOURS_PER_DAY
    monthly = hourly * HOURS_PER_MONTH

    return {
        "hourly": hourly,
        "daily": daily,
        "monthly": monthly
    }


# ==========================================
# CLOUDWATCH METRICS
# ==========================================

def get_metric(
    namespace,
    metric_name,
    dimensions,
    statistic,
    lookback_minutes=15,
    period=300
):

    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(minutes=lookback_minutes)

    response = cloudwatch.get_metric_statistics(
        Namespace=namespace,
        MetricName=metric_name,
        Dimensions=dimensions,
        StartTime=start_time,
        EndTime=end_time,
        Period=period,
        Statistics=[statistic]
    )

    datapoints = response.get("Datapoints", [])

    if not datapoints:
        print(f"No data available for {metric_name}")
        return 0

    if statistic == "Sum":

        value = sum(
            point.get("Sum", 0)
            for point in datapoints
        )

    else:

        values = [
            point[statistic]
            for point in datapoints
            if statistic in point
        ]

        value = mean(values) if values else 0

    print(f"{metric_name}: {value:.3f}")

    return value


# ==========================================
# ASG DISCOVERY
# ==========================================

def discover_auto_scaling_groups():

    response = autoscaling.describe_auto_scaling_groups()
    matching_groups = []

    for group in response.get("AutoScalingGroups", []):

        tags = {
            tag["Key"]: tag["Value"]
            for tag in group.get("Tags", [])
        }

        if tags.get(PROJECT_TAG_KEY) == PROJECT_TAG_VALUE:
            matching_groups.append(group)

    return matching_groups


# ==========================================
# CPU UTILIZATION
# ==========================================

def get_cpu_utilization(
    instance_ids,
    lookback_minutes=15,
    period=300
):

    cpu_values = []

    for instance_id in instance_ids:

        value = get_metric(
            namespace="AWS/EC2",
            metric_name="CPUUtilization",
            dimensions=[
                {
                    "Name": "InstanceId",
                    "Value": instance_id
                }
            ],
            statistic="Average",
            lookback_minutes=lookback_minutes,
            period=period
        )

        cpu_values.append(value)

    return mean(cpu_values) if cpu_values else 0


# ==========================================
# SCALING ACTIVITY CHECK
# ==========================================

def check_scaling_activity(asg_name):

    response = autoscaling.describe_scaling_activities(
        AutoScalingGroupName=asg_name,
        MaxRecords=10
    )

    activities = response.get("Activities", [])

    if not activities:
        print("No previous scaling activities.")
        return False

    latest = max(
        activities,
        key=lambda x: x["StartTime"]
    )

    status = latest.get("StatusCode")
    description = latest.get("Description", "")
    cause = latest.get("Cause", "")

    print(f"Latest scaling activity: {status}")

    if status == "Failed":

        message = f"""
Auto Scaling Failure Alert

ASG: {asg_name}
Status: {status}

Description:
{description}

Cause:
{cause}
"""

        send_notification(
            "AWS Auto Scaling Failure",
            message
        )

        print("Scaling failure detected.")
        return True

    if status == "InProgress":
        print("Scaling activity in progress.")
        return True

    if status == "Successful":

        end_time = latest.get("EndTime")

        if end_time:

            elapsed = (
                datetime.now(timezone.utc) - end_time
            ).total_seconds()

            if elapsed < COOLDOWN_SECONDS:
                print("Cooldown period active.")
                return True

    return False


# ==========================================
# INSTANCE WARM-UP CHECK
# ==========================================

def check_instance_warmup(instance_ids):

    if not instance_ids:
        return False

    response = ec2.describe_instances(
        InstanceIds=instance_ids
    )

    now = datetime.now(timezone.utc)

    for reservation in response.get("Reservations", []):

        for instance in reservation.get("Instances", []):

            instance_id = instance["InstanceId"]
            launch_time = instance["LaunchTime"]

            elapsed = (
                now - launch_time
            ).total_seconds()

            print(
                f"Instance {instance_id} age: "
                f"{elapsed:.0f} seconds"
            )

            if elapsed < INSTANCE_WARMUP_SECONDS:
                print("Instance is warming up.")
                return True

    return False


# ==========================================
# ALB METRICS
# ==========================================

def get_alb_metrics(
    lookback_minutes=15,
    period=300
):

    requests = get_metric(
        namespace="AWS/ApplicationELB",
        metric_name="RequestCount",
        dimensions=[
            {
                "Name": "LoadBalancer",
                "Value": ALB_NAME
            }
        ],
        statistic="Sum",
        lookback_minutes=lookback_minutes,
        period=period
    )

    latency = get_metric(
        namespace="AWS/ApplicationELB",
        metric_name="TargetResponseTime",
        dimensions=[
            {
                "Name": "LoadBalancer",
                "Value": ALB_NAME
            }
        ],
        statistic="Average",
        lookback_minutes=lookback_minutes,
        period=period
    )

    return requests, latency


# ==========================================
# DAILY REPORT
# ==========================================

def generate_daily_report():

    print("Generating daily capacity report.")

    groups = discover_auto_scaling_groups()

    if not groups:

        send_notification(
            "AWS Daily Auto Scaling Report",
            "No matching Auto Scaling Groups were found."
        )

        return

    report = []

    report.append("AWS DAILY CAPACITY AND UTILIZATION REPORT")

    report.append(
        f"Generated: {datetime.now(timezone.utc).isoformat()}"
    )

    report.append("Region: ap-southeast-2")
    report.append("Reporting window: Previous 24 hours")
    report.append("----------------------------------")

    for group in groups:

        asg_name = group["AutoScalingGroupName"]
        desired = group["DesiredCapacity"]
        minimum = group["MinSize"]
        maximum = group["MaxSize"]

        instances = [
            instance["InstanceId"]
            for instance in group.get("Instances", [])
            if instance["LifecycleState"] == "InService"
        ]

        instance_count = len(instances)

        cpu = get_cpu_utilization(
            instances,
            lookback_minutes=1440,
            period=3600
        )

        requests, latency = get_alb_metrics(
            lookback_minutes=1440,
            period=3600
        )

        cost = calculate_ec2_cost(instance_count)

        activity_response = autoscaling.describe_scaling_activities(
            AutoScalingGroupName=asg_name,
            MaxRecords=1
        )

        activities = activity_response.get("Activities", [])

        if activities:
            latest_status = activities[0].get(
                "StatusCode",
                "Unknown"
            )
        else:
            latest_status = "No activity recorded"

        report.append(f"""
Auto Scaling Group: {asg_name}

Minimum Capacity: {minimum}
Desired Capacity: {desired}
Maximum Capacity: {maximum}

InService Instances: {instance_count}
Instance IDs: {instances}

Average CPU Utilization: {cpu:.2f}%

Request Count (24 hours): {requests:.0f}

Average Target Response Time: {latency:.3f} seconds

Latest Scaling Activity: {latest_status}

Estimated EC2 Cost:
Hourly: ${cost['hourly']:.4f}
Daily: ${cost['daily']:.4f}
Monthly: ${cost['monthly']:.2f}

----------------------------------
""")

    report_message = "\n".join(report)

    send_notification(
        "AWS Daily Capacity and Utilization Report",
        report_message
    )

    print("Daily report generated and sent.")


# ==========================================
# SCALING EVALUATION
# ==========================================

def run_scaling_evaluation():

    print("Starting scaling evaluation.")

    groups = discover_auto_scaling_groups()

    if not groups:
        print("No matching ASGs found.")
        return

    for group in groups:

        asg_name = group["AutoScalingGroupName"]
        desired = group["DesiredCapacity"]
        minimum = group["MinSize"]
        maximum = group["MaxSize"]

        instances = [
            instance["InstanceId"]
            for instance in group.get("Instances", [])
            if instance["LifecycleState"] == "InService"
        ]

        print("----------------------------------")
        print(f"ASG: {asg_name}")
        print(f"Desired: {desired}")
        print(f"Minimum: {minimum}")
        print(f"Maximum: {maximum}")

        if check_scaling_activity(asg_name):
            print("Skipping scaling evaluation.")
            continue

        if check_instance_warmup(instances):
            print("Skipping due to warm-up.")
            continue

        cpu = get_cpu_utilization(instances)
        requests, latency = get_alb_metrics()

        print(f"CPU: {cpu:.2f}%")
        print(f"Requests: {requests:.0f}")
        print(f"Latency: {latency:.3f} seconds")

        recommendation = "NO SCALING"
        recommended_capacity = desired

        high_load = (
            cpu >= CPU_SCALE_OUT
            or requests >= REQUESTS_SCALE_OUT
            or latency >= LATENCY_SCALE_OUT
        )

        low_load = (
            cpu <= CPU_SCALE_IN
            and requests <= REQUESTS_SCALE_IN
            and latency <= LATENCY_SCALE_IN
        )

        if high_load:

            if desired < maximum:
                recommendation = "SCALE OUT"
                recommended_capacity = desired + 1
            else:
                recommendation = "MAXIMUM CAPACITY REACHED"

        elif low_load:

            if desired > minimum:
                recommendation = "SCALE IN"
                recommended_capacity = desired - 1
            else:
                recommendation = "MINIMUM CAPACITY REACHED"

        print(f"Recommendation: {recommendation}")
        print(f"Recommended capacity: {recommended_capacity}")

        if recommendation in ["SCALE OUT", "SCALE IN"]:

            current_cost = calculate_ec2_cost(desired)

            new_cost = calculate_ec2_cost(
                recommended_capacity
            )

            message = f"""
Auto Scaling Recommendation

ASG: {asg_name}

Recommendation: {recommendation}

CPU: {cpu:.2f}%
Requests: {requests:.0f}
Latency: {latency:.3f} seconds

Current Capacity: {desired}
Recommended Capacity: {recommended_capacity}

Current Monthly EC2 Estimate:
${current_cost['monthly']:.2f}

Recommended Monthly EC2 Estimate:
${new_cost['monthly']:.2f}

Mode: {'DRY RUN' if DRY_RUN else 'LIVE'}
"""

            send_notification(
                f"AWS {recommendation}",
                message
            )

            if DRY_RUN:
                print("DRY RUN: No actual scaling performed.")

            else:

                autoscaling.set_desired_capacity(
                    AutoScalingGroupName=asg_name,
                    DesiredCapacity=recommended_capacity,
                    HonorCooldown=True
                )

                print("Scaling request submitted.")

        else:
            print("No capacity change required.")


# ==========================================
# MAIN LAMBDA HANDLER
# ==========================================

def lambda_handler(event, context):

    print("EC2 Auto Scaling Capacity Manager started.")

    action = event.get("action", "scale")

    if action == "daily_report":

        print("Daily report execution requested.")

        generate_daily_report()

        return {
            "status": "Daily report completed"
        }

    if action == "scale":

        owner = acquire_lock()

        if owner is None:

            print("Scaling skipped: another execution holds the lock.")

            return {
                "status": "Skipped",
                "reason": "Another scaling execution is active"
            }

        try:

            print("Scaling evaluation requested.")

            run_scaling_evaluation()

            return {
                "status": "Scaling evaluation completed",
                "mode": "DRY RUN" if DRY_RUN else "LIVE"
            }

        finally:
            release_lock(owner)

    print(f"Unknown action: {action}")

    return {
        "status": "Unknown action"
    }
