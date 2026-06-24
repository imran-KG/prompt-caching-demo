output "ecr_repository_url" {
  description = "ECR URL — tag and push your image here before deploying"
  value       = aws_ecr_repository.demo.repository_url
}

output "ecs_cluster_name" {
  description = "ECS cluster name"
  value       = aws_ecs_cluster.demo.name
}

output "ecs_service_name" {
  description = "ECS service name"
  value       = aws_ecs_service.demo.name
}

output "iam_role_arn" {
  description = "ARN of the Bedrock task role (attached to the ECS task)"
  value       = aws_iam_role.bedrock_role.arn
}

output "iam_policy_arn" {
  description = "ARN of the Bedrock invocation policy"
  value       = aws_iam_policy.bedrock_policy.arn
}

output "get_task_ip_command" {
  description = "AWS CLI command to find the public IP of the running Fargate task"
  value       = <<-EOT
    TASK=$(aws ecs list-tasks --cluster ${aws_ecs_cluster.demo.name} --service-name ${aws_ecs_service.demo.name} --query 'taskArns[0]' --output text --region ${var.aws_region})
    ENI=$(aws ecs describe-tasks --cluster ${aws_ecs_cluster.demo.name} --tasks $TASK --region ${var.aws_region} --query 'tasks[0].attachments[0].details[?name==`networkInterfaceId`].value' --output text)
    aws ec2 describe-network-interfaces --network-interface-ids $ENI --region ${var.aws_region} --query 'NetworkInterfaces[0].Association.PublicIp' --output text
  EOT
}
