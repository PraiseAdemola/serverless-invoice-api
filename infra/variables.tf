variable "aws_region" {
  type    = string
  default = "eu-west-1"
}

variable "environment" {
  type        = string
  description = "dev or prod"
  default     = "dev"
  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod."
  }
}

variable "owner" {
  type    = string
  default = "praise"
}

variable "approval_threshold" {
  type        = number
  description = "Invoices above this amount wait for a manual decision"
  default     = 1000
}

variable "alert_email" {
  type        = string
  description = "Gets an email when an invoice is approved or rejected. Leave empty to skip."
  default     = ""
}

variable "throttle_rate" {
  type        = number
  description = "Steady-state requests per second allowed on the API"
  default     = 20
}

variable "throttle_burst" {
  type    = number
  default = 50
}

variable "log_retention_days" {
  type    = number
  default = 14
}
