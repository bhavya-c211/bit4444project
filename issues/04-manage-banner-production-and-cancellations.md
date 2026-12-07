# Manage banner production and cancellations

**Type:** HITL

**User stories:** #17–22, #24

## What to build

Let the owner track each confirmed banner item through Queued, In Production, Ready for Pickup/Delivery, Completed, or Cancelled. Completion is recorded manually after handoff. The owner can correct an item's status backward, cancel individual items, or cancel an order so its remaining active items are cancelled. Retain completed and cancelled history.

Before implementation is considered ready, confirm whether forward status skips are allowed and how a wholly cancelled order is represented, since these behaviors remain open in the PRD.

## Acceptance criteria

- [ ] The owner can view and update the status of each banner item independently.
- [ ] The owner can move an item backward to correct or reopen work; completion is a manual action after handoff.
- [ ] Cancelling one item leaves its sibling items unchanged; cancelling an order cancels its remaining active items.
- [ ] Completed and cancelled history is retained; confirmed orders and cancelled items cannot be deleted.
- [ ] The owner confirms the forward-skip rule and whole-order cancellation representation before those behaviors are finalized.
- [ ] Flask HTTP integration tests verify item status updates, cancellation behavior, and retained history in MySQL.

## Blocked by

- [#3 Confirm orders and queue banner items](./03-confirm-orders-queue-items.md)
