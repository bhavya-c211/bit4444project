# View orders on the due-date calendar

**Type:** HITL

**User stories:** #28–32

## What to build

Deliver a month calendar that displays orders by their due date, lets the owner open an order's details, and summarizes mixed item progress with compact per-status counts. Active orders appear by default, with a way to include completed and cancelled history.

Before implementation is considered ready, confirm whether Draft orders appear on the calendar; that behavior remains open in the PRD.

## Acceptance criteria

- [ ] The owner can view orders in a month calendar by their order-level due date.
- [ ] Selecting a calendar order opens its details; due dates are changed through the order form, not by dragging.
- [ ] Active orders appear by default, and a filter can include completed and cancelled history.
- [ ] An order with mixed item progress appears once with compact counts for its item statuses.
- [ ] The owner confirms Draft visibility before calendar behavior is finalized.
- [ ] Flask HTTP integration tests verify month results, details navigation, history filtering, and mixed-status summaries against MySQL data.

## Blocked by

- [#3 Confirm orders and queue banner items](./03-confirm-orders-queue-items.md)
- [#4 Manage banner production and cancellations](./04-manage-banner-production-and-cancellations.md)
