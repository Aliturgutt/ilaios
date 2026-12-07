mock_provider "aws" {
  mock_data "aws_caller_identity" {
    defaults = {
      account_id = "101180464425"
    }
  }
  mock_data "aws_iam_policy_document" {
    defaults = {
      json = "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":[\"sts:AssumeRole\"],\"Principal\":{\"Service\":\"ecs-tasks.amazonaws.com\"}}]}"
    }
  }

  mock_resource "aws_iam_role" {
    defaults = { arn = "arn:aws:iam::101180464425:role/mock-only" }
  }
  mock_resource "aws_ecs_task_definition" {
    defaults = { arn = "arn:aws:ecs:eu-central-1:101180464425:task-definition/mock-only:1" }
  }
  mock_resource "aws_ecs_cluster" {
    defaults = { arn = "arn:aws:ecs:eu-central-1:101180464425:cluster/mock-only", id = "arn:aws:ecs:eu-central-1:101180464425:cluster/mock-only" }
  }
  mock_resource "aws_lb" {
    defaults = { arn = "arn:aws:elasticloadbalancing:eu-central-1:101180464425:loadbalancer/app/mock-only/0123456789abcdef" }
  }
  mock_resource "aws_lb_target_group" {
    defaults = { arn = "arn:aws:elasticloadbalancing:eu-central-1:101180464425:targetgroup/mock-only/0123456789abcdef" }
  }

}

variables {
  enable_canary            = true
  release_state            = "PRODUCTION"
  desired_count            = 2
  canary_ipv4_cidrs        = ["192.0.2.1/32"]
  image_digest             = "sha256:1111111111111111111111111111111111111111111111111111111111111111"
  certificate_arn          = "arn:aws:acm:eu-central-1:101180464425:certificate/test-only"
  control_plane_secret_arn = "arn:aws:secretsmanager:eu-central-1:101180464425:secret:test-only"
}

run "pause_preserves_state_and_removes_ingress" {
  command = plan
  variables {
    maintenance_paused = true
    desired_count      = 0
  }
  assert {
    condition     = length(aws_lb.canary) == 0 && length(aws_lb_listener.https) == 0 && length(aws_lb_target_group.runtime) == 1
    error_message = "Pause must remove ingress while retaining the target group."
  }
  assert {
    condition     = length(aws_ecs_service.runtime) == 1 && aws_ecs_service.runtime[0].desired_count == 0 && length(aws_ecs_service.runtime[0].load_balancer) == 0
    error_message = "Pause must preserve the same service with zero tasks and no ALB attachment."
  }
  assert {
    condition     = length(aws_efs_file_system.state) == 1 && aws_efs_file_system.state[0].encrypted && length(aws_efs_access_point.state) == 1 && length(aws_efs_mount_target.state) == 2
    error_message = "Pause must retain encrypted storage and its access paths."
  }
  assert {
    condition     = length(aws_ecs_task_definition.runtime) == 1 && length(aws_vpc.canary) == 1 && length(aws_cloudwatch_log_group.runtime) == 1
    error_message = "Pause must retain the task definition, network and logs."
  }
  assert {
    condition     = output.maintenance_paused && output.canary_dns_target == null
    error_message = "Pause must not advertise an ALB hostname."
  }
}

run "active_production_defaults_remain" {
  command = plan
  assert {
    condition     = !output.maintenance_paused && length(aws_lb.canary) == 1 && length(aws_lb_listener.https) == 1 && aws_ecs_service.runtime[0].desired_count == 2
    error_message = "Active production configuration must retain its existing count and ingress."
  }
}

run "reject_pause_with_running_tasks" {
  command = plan
  variables {
    maintenance_paused = true
    desired_count      = 2
  }
  expect_failures = [var.desired_count]
}

run "reject_pause_that_disables_stateful_resources" {
  command = plan
  variables {
    enable_canary      = false
    maintenance_paused = true
    desired_count      = 0
  }
  expect_failures = [var.desired_count]
}

run "reject_unapproved_zero_active_count" {
  command = plan
  variables {
    desired_count = 0
  }
  expect_failures = [var.desired_count]
}
