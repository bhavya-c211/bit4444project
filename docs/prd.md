# PRD: Custom Banner Order Management Web Application

## Problem Statement

The banner-shop owner needs one place to manage custom banner orders, monitor their due dates, and understand production progress across orders that may contain multiple banners. Without a shared order view, it is difficult to spot overdue work, see what is coming due, and retain a dependable history of completed or cancelled work.

## Solution

Build a single-user web application for creating and managing custom banner orders. The home page will list upcoming orders (with any past-due order kept at the top and marked overdue) next to the most recently completed orders. A month calendar will organize active orders by their order-level due date and summarize each order's item-level production progress.

The application will use Python Flask, MySQL, and PyMySQL. The first version will not include charts or artwork uploads. No login or account-management flow is needed.

## User Stories

1. As the banner-shop owner, I want to open the application without a login flow, so that I can manage my own orders directly.
2. As the banner-shop owner, I want a home page that shows my upcoming orders next to my recently completed orders, so that I can see what to work on and what I just finished.
3. As the banner-shop owner, I want the upcoming section to show up to 10 confirmed orders that still have unfinished items, sorted soonest first, with a past-due order kept at the top and marked overdue, so that I can prioritize near-term work and late work never disappears.
4. As the banner-shop owner, I want Draft orders excluded from the upcoming section, so that unconfirmed work does not appear alongside committed work.
5. As the banner-shop owner, I want to create an order as a Draft, so that I can capture details before confirming the work.
6. As the banner-shop owner, I want each order linked to a customer record, so that I can identify who requested the work and reach them.
7. As the banner-shop owner, I want an order creation date recorded, so that I can understand when the request entered the shop.
8. As the banner-shop owner, I want one date-only due date per order, so that all items in the order share a clear delivery target.
9. As the banner-shop owner, I want to add multiple banner items to one order, so that a customer's related banners can be managed together.
10. As the banner-shop owner, I want to record each item's numeric width and height with an explicit unit, so that production dimensions are unambiguous.
11. As the banner-shop owner, I want to record an item's material as free text, so that I can describe materials without being restricted to a fixed catalog.
12. As the banner-shop owner, I want to record each item's quantity, so that the required production count is clear.
13. As the banner-shop owner, I want to record artwork or design notes or a reference, so that production has the relevant creative direction without requiring file uploads.
14. As the banner-shop owner, I want to add staff notes to an order, so that operational details can be retained with the order.
15. As the banner-shop owner, I want to confirm a Draft order, so that its banner items can enter production tracking.
16. As the banner-shop owner, I want each item to start as Queued when its order is confirmed, so that unstarted production work is distinguishable from active work.
17. As the banner-shop owner, I want to move each item through Queued, In Production, Ready for Pickup/Delivery, and Completed, so that the progress of items in the same order can differ.
18. As the banner-shop owner, I want to mark an item Completed only after I manually confirm pickup or delivery, so that completion reflects an actual handoff.
19. As the banner-shop owner, I want to move an item's status backward when correcting or reopening work, so that the displayed progress can be repaired when circumstances change.
20. As the banner-shop owner, I want to cancel an individual item without cancelling its sibling items, so that partial order changes do not stop unaffected work.
21. As the banner-shop owner, I want to cancel an entire order and have its remaining active items cancelled, so that whole-order cancellation is reflected consistently.
22. As the banner-shop owner, I want completed and cancelled records retained, so that I can refer to order history later.
23. As the banner-shop owner, I want to delete an unconfirmed Draft, so that abandoned preliminary work can be removed.
24. As the banner-shop owner, I want confirmed orders and cancelled items protected from deletion, so that committed and historical work remains auditable.
25. As the banner-shop owner, I want to choose Pickup or Delivery for an order, so that the intended handoff is clear.
26. As the banner-shop owner, I want a delivery address required for Delivery orders, so that delivery work has a destination.
27. As the banner-shop owner, I want to change an order's due date through its order form, so that scheduling changes are explicit and deliberate.
28. As the banner-shop owner, I want a month calendar organized by order due date, so that I can see the workload across the month.
29. As the banner-shop owner, I want to select a calendar order and open its details, so that I can review or update the order.
30. As the banner-shop owner, I want active orders shown on the calendar by default, so that current work is easy to scan.
31. As the banner-shop owner, I want a calendar filter that includes completed and cancelled orders, so that I can inspect historical work when needed.
32. As the banner-shop owner, I want an order with mixed item progress to appear once with compact counts by item status, so that I can see partial progress without a misleading single status.
33. As the banner-shop owner, I want an order considered overdue when its due date has passed and at least one item is neither Completed nor Cancelled, so that partially unfinished orders remain visible as late.
34. ~~As the banner-shop owner, I want to search by customer or order reference, so that I can quickly find a particular order.~~ (Cut from the first version; see Out of Scope.)
35. ~~As the banner-shop owner, I want to filter orders by due-date range and status, including historical records, so that I can focus on the work relevant to a task.~~ (Cut from the first version; see Out of Scope.)
36. As the banner-shop owner, I want order and item data to persist in MySQL, so that records remain available between application visits.
37. As the banner-shop owner, I want to create, view, and edit customer records with a required name and Instagram handle and optional phone and email, so that customer details can be maintained for future orders.
38. As the banner-shop owner, I want to select an existing customer when creating an order, so that I do not have to re-enter details for a returning customer.
39. As the banner-shop owner, I want to delete a customer who has no orders, so that I can remove unused customer records.
40. As the banner-shop owner, I want customers with orders protected from deletion, so that order history retains its customer.
41. As the banner-shop owner, I want invalid customer, order, and banner-item input rejected with a clear message while keeping what I typed in the form, so that I can correct errors without re-entering valid data.
42. As the banner-shop owner, I want the home page to list my last 6 completed orders, so that I can quickly look up recently finished work.

## Implementation Decisions

- Use Python Flask for the web application.
- Use MySQL for persistent application data and PyMySQL for database connectivity.
- Support one application user: the shop owner. Do not add authentication, login, account management, or role-based access.
- Represent Customers, Orders, and banner items as separate entities. A Customer has many Orders, and each Order belongs to one Customer. A Customer has a required name and Instagram handle and optional phone and email; customers can be created, viewed, and edited, and a customer with orders cannot be deleted. When creating an order for a returning customer, select the existing Customer record. An Order owns its creation date, one due date, fulfillment method, optional delivery address, staff notes, and Draft/Confirmed state. Each banner item owns its dimensions and unit, material, quantity, artwork/design notes or reference, and production status.
- Keep order confirmation at the order level. After confirmation, track production status independently per banner item.
- Use the item statuses Queued, In Production, Ready for Pickup/Delivery, Completed, and Cancelled. Completion is an explicit manual action after handoff. Item status changes are not automatic; staff may move an item backward to correct or reopen work.
- Cancelling an item does not affect other items. Cancelling an order cancels its remaining active items. Completed and cancelled history is retained; Draft orders may be deleted, but confirmed orders and cancelled items may not.
- Use a date-only order due date. The calendar's month view displays orders by that date; due dates are edited through the order form, not by drag-and-drop.
- The calendar shows active orders by default and offers a way to include completed/cancelled history. For mixed item statuses, show the order once with a compact count per status.
- The home page shows two columns: Upcoming (up to 10 confirmed orders with unfinished items, sorted by due date, past-due orders first and marked overdue) and Recently Completed (the last 6 confirmed orders whose items are all Completed or Cancelled with at least one Completed, most recent due date first, because orders store no completion time). Drafts and cancelled orders are excluded from both.
- Store dimensions as numeric width and height values with an explicit unit per item. Keep material free text. Do not store uploaded artwork files in the first version.
- Reject invalid input with a clear message and preserve the values entered in the form. Require Customer name and Instagram handle; require a Customer and due date for each Order; reject a due date in the past when creating an Order; require banner width, height, and quantity to be numbers greater than 0; require unit and material for every banner item; and require a delivery address when the Order's fulfillment method is Delivery.
- Do not generate charts in the first version. If charts are added later, use FusionCharts.

## Testing Decisions

- Test observable behavior through Flask's HTTP test client and an isolated MySQL test database; do not make a browser end-to-end suite a prerequisite for this feature.
- Cover user-visible request/response behavior and persisted results, rather than private functions or internal implementation structure.
- Exercise the key workflows through the HTTP boundary: create and edit Draft orders, confirm orders, add multiple items, update item statuses (including backward correction and cancellation), update due dates and fulfillment details, and verify retained history.
- Verify home-page overdue/upcoming selection and ordering, calendar month results and history filtering, and mixed-status summaries against persisted records.
- Verify that a due order remains overdue while at least one item is unfinished, and stops being overdue when every item is Completed or Cancelled.
- The workspace contains no existing application modules, test suite, or testing conventions to extend. Establish the Flask HTTP/database integration tests as the initial test seam.

## Out of Scope

- Order search and filters (user stories #34-35, issue 07). Cut from the first version: with a small number of orders, the calendar, the orders list, and the home page already make orders easy to find.
- Authentication, login, user accounts, multiple staff users, permissions, and customer-facing access.
- Charts and reporting dashboards in the first version.
- Artwork or proof file uploads.
- Per-item due dates; all items in an order share the order due date.
- Drag-and-drop calendar rescheduling.
- A fixed material catalog.
- Automated status advancement or automatic completion on a scheduled date.
- Deleting confirmed orders or cancelled items.

## Further Notes

- The workspace currently contains no application code, domain glossary, ADRs, or test suite. No existing project terminology or architecture could be carried forward.
- Order-reference generation and the delivery-address format remain to be decided.
- The exact treatment of orders due today, Draft visibility on the calendar, and whether item statuses may skip forward between stages remain open.
- Hosting/deployment details and the required MySQL runtime configuration have not been specified.
