# Search and filter orders

> **Status: Cut.** Not built in the first version. See [docs/prd-changelog.md](../docs/prd-changelog.md) and the PRD's Out of Scope section.

**Type:** HITL

**User stories:** #34–35

## What to build

Let the owner find orders by customer or order reference and narrow results by due-date range and order/item status, including historical records.

Before implementation is considered ready, confirm how order references are generated, since their format remains open in the PRD.

## Acceptance criteria

- [ ] The owner can search orders by customer and order reference.
- [ ] The owner can filter by due-date range and order/item status, including completed and cancelled history.
- [ ] Search and filters can be combined without excluding matching historical orders.
- [ ] The owner confirms the order-reference behavior before search behavior is finalized.
- [ ] Flask HTTP integration tests verify search and filter results against persisted MySQL data.

## Blocked by

- [#3 Confirm orders and queue banner items](./03-confirm-orders-queue-items.md)
- [#4 Manage banner production and cancellations](./04-manage-banner-production-and-cancellations.md)
