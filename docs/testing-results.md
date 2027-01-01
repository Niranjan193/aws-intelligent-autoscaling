# Testing Results

The following tests were performed during the AWS hands-on implementation.

| Test | Expected Result | Status |
|---|---|---|
| EC2 instance launch | Instance running | Passed |
| SSH connection | Connect using PEM key | Passed |
| Application service | project-app.service active | Passed |
| Application health check | Healthy response on port 5000 | Passed |
| ALB access | Application accessible through ALB DNS | Passed |
| Target group health | Healthy targets | Passed |
| ASG discovery | Discover ASG using Project tag | Passed |
| CloudWatch metrics | Read CPU, request and latency metrics | Passed |
| Lambda execution | Scaling evaluation successful | Passed |
| DynamoDB lock | Lock acquired and released | Passed |
| SNS notification | Email notification received | Passed |
| Daily report | Daily report email received | Passed |
| EventBridge scaling schedule | Runs every 5 minutes | Passed |
| EventBridge daily schedule | Runs at 9 AM India time | Passed |

## Scaling Validation

Scale-out and scale-in recommendation logic was tested.

The project currently uses dry-run mode. Actual EC2 capacity changes are disabled.

## Monitoring

CloudWatch Logs are used to review Lambda executions and scaling decisions.

## Notes

- Tests reflect the implementation and verification performed in the AWS practice environment.
- Cost values are estimates, not actual billing records.
- Live scaling is not enabled.
- Scaling recommendations are generated in dry-run mode; actual Auto Scaling Group capacity remains unchanged by Lambda.
