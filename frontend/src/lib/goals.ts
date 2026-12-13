import type { Goal } from '../types/profile'

export const GOALS: readonly Goal[] = [
  {
    id: 'aws-foundations',
    title: 'Deploy AWS foundations with Terraform',
    detail: 'VPC, subnet, SG, EC2, S3',
  },
  {
    id: 'interview',
    title: 'Pass a Terraform interview',
    detail: 'Concepts and scenarios',
  },
  {
    id: 'migrate',
    title: 'Migrate an AWS project',
    detail: 'From console to code',
  },
  {
    id: 'custom',
    title: 'Something else',
    detail: 'Type your own goal',
  },
]
