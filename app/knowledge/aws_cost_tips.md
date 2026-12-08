# AWS cost guidance

## Tagging resources for cost allocation
Tags such as project, environment and owner show which team or application causes each cost. Untagged resources cannot be attributed to anyone. Use the same tag keys everywhere, and activate them as cost allocation tags in the Billing console so they appear in cost reports.

## Investigating a sudden cost spike
Find which service and which resource caused the jump, then look at what changed that day: a new deployment, autoscaling, a runaway job or heavy data transfer. Cost Explorer can break spend down by service and usage type. Set up AWS Budgets alerts and Cost Anomaly Detection so future spikes are reported quickly.

## Right-sizing EC2 instances
Compare an instance's CPU and memory use in CloudWatch with its size. Instances that stay mostly idle can move to a smaller type. Development and test instances can be stopped outside working hours. AWS Compute Optimizer can suggest sizes.

## Savings Plans and Reserved Instances
Committing to a steady level of usage for one or three years gives a lower price than on-demand. Commit only to the baseline you are sure to keep using, and leave spiky or experimental workloads on-demand.

## NAT Gateway costs
A NAT Gateway is charged per hour and per gigabyte processed, so heavy outbound traffic can become expensive. Gateway VPC endpoints for S3 and DynamoDB let private subnets reach those services without going through the NAT Gateway, and they have no additional charge.

## S3 storage costs
Lifecycle rules can move older objects to cheaper storage classes and delete data you no longer need. Also clean up incomplete multipart uploads and old object versions, which keep costing money without showing up in normal listings. S3 Intelligent-Tiering helps when access patterns are unknown.

## CloudWatch Logs costs
Log groups keep data forever unless you set a retention period, and very chatty applications can generate large ingestion charges. Set retention per log group, lower log verbosity in production, and avoid logging full request bodies.

## Unused EBS volumes and snapshots
EBS volumes that are not attached to any instance, and old snapshots, are still billed. Review them regularly and delete the ones you no longer need after confirming they are not required for backups.

## Database costs with RDS
Non-production databases that sit idle can be stopped or scheduled to run only when needed. Right-size instances using CPU and memory metrics, and remove old manual snapshots that are no longer needed.
