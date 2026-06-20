# D01 v1.0 状态机

- 状态：Implemented
- Owner：Maintainer / D01 contracts owner
- 可执行源：`packages/contracts/src/codereview_mas_contracts/state_machines.py`

## Task

允许的转换：

- `queued -> running | cancelled | failed`
- `running -> waiting_approval | completed | failed | cancelled`
- `waiting_approval -> running | completed | failed | cancelled`
- `completed`、`failed`、`cancelled` 是终态

Heartbeat 和 cancellation-requested 是事实记录，不自行改变投影状态。真正进入
cancelled 只能由 `TaskCancelledEvent` 完成。

## Issue

允许的转换：

- `hypothesis -> grounded | rejected`
- `grounded -> accepted | rejected | human_review`
- `accepted -> fixed | rejected | human_review`
- `human_review -> accepted | rejected`
- `fixed`、`rejected` 是终态

任何未列出的转换都抛出 `ValueError`。有效、无效和终态转换由
`tests/unit/contracts/test_state_machines.py` 覆盖。

## PatchCandidate

- `proposed -> verification_pending | rejected | superseded`
- `verification_pending -> verified | rejected | superseded`
- `verified -> superseded`
- `rejected`、`superseded` 是终态

数据库 CHECK 只约束合法状态值，领域函数负责转换合法性。
