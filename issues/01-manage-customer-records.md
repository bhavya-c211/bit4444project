# Manage customer records

**Type:** AFK

**User stories:** #37, #39, #40, and customer validation from #41

## What to build

Deliver an end-to-end customer directory: the owner can create, view, edit, and delete customer records. Each customer has a required name and Instagram handle and optional phone and email. Customers with orders cannot be deleted. Persist the records in MySQL and expose the behavior through the Flask application.

## Acceptance criteria

- [ ] The owner can create, view, and edit customers with the specified fields.
- [ ] Missing customer name or Instagram handle is rejected with a clear message, and the form retains the entered values.
- [ ] A customer with no orders can be deleted; a customer with orders cannot be deleted.
- [ ] Flask HTTP integration tests against an isolated MySQL database verify the customer workflows and deletion rule.

## Blocked by

None - can start immediately.
