Intelligent EC2 Auto Scaling Capacity Management and Cost Optimization

Project Overview

This project implements an automated EC2 Auto Scaling capacity management solution using AWS Lambda, Amazon CloudWatch, Python, and Boto3.

The solution monitors application performance and EC2 resource utilization, evaluates scaling requirements, and generates scale-out or scale-in recommendations.

It also provides daily capacity reports, cost estimates, logging, and SNS notifications.

Architecture

flowchart TD
    A[Amazon CloudWatch Metrics] --> B[AWS Lambda - Python Boto3]
    C[Amazon EventBridge - Every 5 Minutes] --> B
    D[Amazon EventBridge - Daily Schedule] --> B
    B --> E[Auto Scaling Group]
    B --> F[DynamoDB Scaling Lock]
    B --> G[Amazon SNS Notifications]
    B --> H[CloudWatch Logs]
    I[Application Load Balancer] --> J[Target Group]
    J --> E

AWS Services Used

- Amazon EC2
- EC2 Auto Scaling Group
- Application Load Balancer
- Amazon CloudWatch
- AWS Lambda
- Amazon EventBridge
- Amazon SNS
- Amazon DynamoDB
- AWS IAM
- Python and Boto3

Key Features

1. Automatic discovery of Auto Scaling Groups using resource tags.
2. CloudWatch metric collection.
3. CPU utilization monitoring.
4. Application request monitoring.
5. Target response-time monitoring.
6. Scale-out and scale-in recommendations.
7. Minimum and maximum capacity validation.
8. Cooldown and instance warm-up validation.
9. DynamoDB-based duplicate-scaling protection.
10. Dry-run mode.
11. Estimated EC2 running cost.
12. SNS email notifications.
13. Daily capacity and utilization reports.
14. Scaling activity and failure monitoring.

Scaling Configuration

Metric| Scale Out| Scale In
CPU utilization| 70%| 30%
Request count| 100| 30
Target response time| 1 second| 0.5 seconds

The automation evaluates metrics and generates recommendations based on the configured thresholds.

Automation Schedule

- Every 5 minutes: capacity evaluation.
- Daily at 9:00 AM IST: capacity and utilization report.

Safety Controls

- Minimum and maximum capacity validation.
- Cooldown validation.
- Instance warm-up validation.
- DynamoDB distributed lock.
- Dry-run mode to prevent unintended capacity changes.

Current Execution Mode

DRY_RUN = True

The project currently generates scaling recommendations without changing the actual Auto Scaling Group capacity.

The recommendation logic and daily reporting workflow have been tested.

Repository Structure

aws-intelligent-autoscaling/
├── README.md
├── .gitignore
├── lambda/
│   └── lambda_function.py
├── iam/
│   └── lambda-policy.json
├── architecture/
├── screenshots/
└── docs/
    ├── project-overview.md
    └── testing-results.md

Documentation

- "Project Overview" (docs/project-overview.md)
- "Testing Results" (docs/testing-results.md)

Region

AWS Asia Pacific (Sydney) — "ap-southeast-2"

Important Note

Cost values are estimates and may vary depending on AWS region, instance type, usage, and other AWS services. This project does not implement EC2 automatic recovery.
---

## Project Screenshots

### 1. Auto Scaling Group
![Auto Scaling Group](screenshots/01-autoscaling-group.png)

### 2. EC2 Instances
![EC2 Instances](screenshots/02-ec2-instances.png)

### 3. Target Group Health
![Target Group Healthy](screenshots/03-target-group-healthy.png)

### 4. Application Load Balancer
![Application Load Balancer](screenshots/04-application-load-balancer.png)

### 5. Lambda Configuration
![Lambda Function Name](screenshots/05a-lambda-function-name.png)

![Lambda Runtime](screenshots/05b-lambda-runtime.png)

### 6. CloudWatch Logs
![CloudWatch Logs](screenshots/06a-lambda-cloudwatch-logs.png)
![CloudWatch Logs](screenshots/06b-lambda-cloudwatch-logs.png)
![CloudWatch Logs](screenshots/06c-lambda-cloudwatch-logs.png)

### 7. EventBridge Schedules
![Five Minute Rule](screenshots/07a-five-minute-rule.png)

![Daily Report Rule](screenshots/07b-daily-report-rule.png)

### 8. SNS Notification
![Scale Out Recommendation](screenshots/08-scale-out-recommendation.png)
