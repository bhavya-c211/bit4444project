# Show upcoming and overdue orders

**Type:** AFK

**User stories:** #2–4, #33

## What to build

Show the owner overdue orders separately from upcoming orders on the home page. Exclude Drafts from the upcoming list and show up to the next 10 eligible orders with future due dates, soonest first.

## Acceptance criteria

- [ ] The home page presents overdue orders in a separate section.
- [ ] An order is overdue when its due date has passed and at least one item is neither Completed nor Cancelled.
- [ ] The upcoming section excludes Draft orders and shows up to 10 eligible future-due orders sorted soonest first.
- [ ] Selecting an order opens its details.
- [ ] Flask HTTP integration tests verify the overdue rule, upcoming selection, and ordering using persisted MySQL data.

## Blocked by

- [#3 Confirm orders and queue banner items](./03-confirm-orders-queue-items.md)
- [#4 Manage banner production and cancellations](./04-manage-banner-production-and-cancellations.md)
