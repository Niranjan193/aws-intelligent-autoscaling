# Project Overview

## Project Name
Intelligent EC2 Auto Scaling Capacity Management and Cost Optimization

## Objective
To automate EC2 Auto Scaling Group capacity management using AWS Lambda, Python (Boto3), CloudWatch, DynamoDB and SNS.

The solution evaluates application demand and infrastructure utilization and recommends scaling actions to improve availability and control infrastructure costs.

## Architecture Components

| AWS Service | Purpose |
|---|---|
| Amazon EC2 | Runs the application |
| Auto Scaling Group | Manages EC2 capacity |
| Application Load Balancer | Distributes application traffic |
| Amazon CloudWatch | Collects CPU, request and latency metrics |
| AWS Lambda | Executes scaling evaluation |
| Amazon EventBridge | Triggers scheduled automation |
| Amazon DynamoDB | Prevents duplicate scaling executions |
| Amazon SNS | Sends notifications and daily reports |
| AWS IAM | Controls service permissions |

## Scaling Logic

### Scale Out
A scale-out recommendation is generated when any of these conditions is met:

- CPU utilization >= 70%
- Request count >= 100
- Target response time >= 1 second

### Scale In
A scale-in recommendation is generated when all these conditions are met:

- CPU utilization <= 30%
- Request count <= 30
- Target response time <= 0.5 seconds

### Safety Controls

- Minimum and maximum ASG capacity validation.
- Cooldown validation.
- Instance warm-up validation.
- DynamoDB conditional lock to prevent concurrent scaling executions.
- Dry-run mode to evaluate recommendations without changing ASG capacity.

## Automation

- Scaling evaluation scheduled every 5 minutes.
- Daily capacity report scheduled at 9:00 AM India time.
- SNS notifications for scaling recommendations and failures.
- Daily utilization and estimated EC2 cost reporting.

## Deployment Region

Asia Pacific (Sydney) - ap-southeast-2

## Current Operating Mode

DRY_RUN = True

The current configuration generates scaling recommendations without making actual capacity changes.

## Cost Estimation

The project calculates illustrative hourly, daily and monthly EC2 compute estimates using the configured instance-hourly rate.

These estimates exclude other AWS charges such as EBS, load balancing and data transfer.
