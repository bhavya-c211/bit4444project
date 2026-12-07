# Confirm orders and queue banner items

**Type:** AFK

**User stories:** #15–16

## What to build

Let the owner confirm a Draft order. On confirmation, its banner items enter production tracking in the Queued state.

## Acceptance criteria

- [ ] The owner can confirm a Draft order.
- [ ] Every banner item in the confirmed order starts as Queued.
- [ ] Confirmation and resulting item states persist in MySQL and are visible through the application.
- [ ] Flask HTTP integration tests verify confirmation and initial item states.

## Blocked by

- [#2 Create and edit Draft orders](./02-create-edit-draft-orders.md)
