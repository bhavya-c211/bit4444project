# Create and edit Draft orders

**Type:** AFK

**User stories:** #5–14, #23, #25–27, #38, and order/item validation from #41

## What to build

Deliver an end-to-end Draft order workflow. The owner selects an existing customer, records the order details, and adds one or more banner items. The owner can edit or delete a Draft. Validate the specified customer, due-date, item, and delivery requirements, and retain entered form values when validation fails. Persist orders and items in MySQL.

## Acceptance criteria

- [ ] The owner can create and edit a Draft order linked to an existing customer, with creation date, due date, fulfillment method, optional delivery address, and notes.
- [ ] The owner can add multiple banner items, each with numeric width, height, quantity, explicit unit, required material, and optional artwork/design notes or reference.
- [ ] An order cannot be created without a customer and due date; a due date in the past is rejected when creating an order.
- [ ] Width, height, and quantity must be numbers greater than 0; unit and material are required for every item; Delivery requires an address.
- [ ] Invalid submissions show clear messages and retain entered values. A Draft can be deleted; a confirmed order cannot be deleted.
- [ ] Flask HTTP integration tests against an isolated MySQL database verify customer selection, Draft persistence, validation, and deletion behavior.

## Blocked by

- [#1 Manage customer records](./01-manage-customer-records.md)
