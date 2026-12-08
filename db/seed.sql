-- Demo data for the Banner Orders app.
--
-- Run it after the app has started at least once (the app creates the tables
-- from db/schema.sql on startup). From the project folder:
--
--   PowerShell:
--     Get-Content db/seed.sql -Raw | docker compose exec -T database mysql -ubanner_orders -pbanner_orders_dev banner_orders
--   macOS / Linux / Git Bash:
--     docker compose exec -T database mysql -ubanner_orders -pbanner_orders_dev banner_orders < db/seed.sql
--
-- WARNING: this replaces ALL existing customers, orders, and banner items.
--
-- Due dates are relative to the day the script runs (CURDATE()), so the demo
-- always has overdue, due-today, and upcoming orders on the home page and calendar.
--
-- Data rules this file follows (same as the app):
--   * Draft orders have no production status on their items (NULL).
--   * Items in Confirmed orders have a production status.
--   * Cancelled orders keep Completed items; every other item is Cancelled.
--   * Width, height, and quantity are greater than 0; quantity is a whole number.

SET FOREIGN_KEY_CHECKS = 0;
DELETE FROM banner_items;
DELETE FROM orders;
DELETE FROM customers;
ALTER TABLE banner_items AUTO_INCREMENT = 1;
ALTER TABLE orders AUTO_INCREMENT = 1;
ALTER TABLE customers AUTO_INCREMENT = 1;
SET FOREIGN_KEY_CHECKS = 1;

-- ---------------------------------------------------------------------------
-- Customers (customer 8 has no orders, so it can be deleted in the demo)
-- ---------------------------------------------------------------------------
INSERT INTO customers (id, name, instagram_handle, phone, email) VALUES
    (1, 'Maya Patel',          '@maya.makes',        '540-555-0101', 'maya.patel@example.com'),
    (2, 'Jordan Lee',          '@jordanlee.events',  NULL,           'jordan.lee@example.com'),
    (3, 'Hokie Dance Club',    '@hokiedance',        NULL,           'hokiedance@example.com'),
    (4, 'Sofia Ramirez',       '@sofia.ramirez',     '540-555-0144', NULL),
    (5, 'Blacksburg Bakery',   '@bburgbakes',        '540-555-0188', 'orders@bburgbakery.example.com'),
    (6, 'Ethan Nguyen',        '@ethan.ng',          NULL,           NULL),
    (7, 'Grace Kim',           '@gracekim.design',   '540-555-0172', 'grace.kim@example.com'),
    (8, 'Chris Johnson',       '@cj_photos',         NULL,           NULL);

-- ---------------------------------------------------------------------------
-- Orders (one customer has many orders)
-- ---------------------------------------------------------------------------
INSERT INTO orders (id, customer_id, created_at, due_date, status, fulfillment_method, delivery_address, notes) VALUES
    -- Overdue: past due date with unfinished items
    (1,  1, CURDATE() - INTERVAL 14 DAY, CURDATE() - INTERVAL 3 DAY,  'Confirmed', 'Pickup',   NULL,
         'Graduation party banner. Customer asked to pick up after 5pm.'),
    -- Due today
    (2,  2, CURDATE() - INTERVAL 10 DAY, CURDATE(),                   'Confirmed', 'Delivery', '214 Main St, Blacksburg, VA 24060',
         'Birthday banner, gold and white.'),
    -- Upcoming, with mixed item progress
    (3,  3, CURDATE() - INTERVAL 9 DAY,  CURDATE() + INTERVAL 2 DAY,  'Confirmed', 'Pickup',   NULL,
         'Spring showcase: stage banner plus two table banners.'),
    (4,  4, CURDATE() - INTERVAL 7 DAY,  CURDATE() + INTERVAL 5 DAY,  'Confirmed', 'Delivery', '88 Oak Ln, Christiansburg, VA 24073',
         'Baby shower. Pastel colors, name "Baby Luna".'),
    (5,  5, CURDATE() - INTERVAL 6 DAY,  CURDATE() + INTERVAL 9 DAY,  'Confirmed', 'Pickup',   NULL,
         'Grand opening banner for the storefront window.'),
    (6,  7, CURDATE() - INTERVAL 4 DAY,  CURDATE() + INTERVAL 16 DAY, 'Confirmed', 'Delivery', '1500 University City Blvd, Blacksburg, VA 24060',
         'Wedding welcome sign.'),
    (7,  4, CURDATE() - INTERVAL 2 DAY,  CURDATE() + INTERVAL 25 DAY, 'Confirmed', 'Pickup',   NULL,
         'Quinceanera banner. Confirmed after deposit.'),
    -- Drafts: waiting for the customer to agree to the price/design
    (8,  6, CURDATE() - INTERVAL 1 DAY,  CURDATE() + INTERVAL 12 DAY, 'Draft',     'Pickup',   NULL,
         'Fantasy football draft party banner. Waiting on final design.'),
    (9,  5, CURDATE(),                   CURDATE() + INTERVAL 20 DAY, 'Draft',     'Delivery', '301 N Main St, Blacksburg, VA 24060',
         'Seasonal menu banner. Quote sent, waiting for approval.'),
    -- History: finished and cancelled orders (hidden unless history is shown)
    (10, 1, CURDATE() - INTERVAL 30 DAY, CURDATE() - INTERVAL 10 DAY, 'Confirmed', 'Pickup',   NULL,
         'Retirement party banner. Picked up on time.'),
    (11, 2, CURDATE() - INTERVAL 12 DAY, CURDATE() + INTERVAL 7 DAY,  'Cancelled', 'Pickup',   NULL,
         'Event was cancelled; the finished banner was already handed off.'),
    -- More finished orders for the home page's "Recently Completed" list
    (12, 3, CURDATE() - INTERVAL 25 DAY, CURDATE() - INTERVAL 5 DAY,  'Confirmed', 'Pickup',   NULL,
         'Fall recital banner.'),
    (13, 7, CURDATE() - INTERVAL 28 DAY, CURDATE() - INTERVAL 8 DAY,  'Confirmed', 'Delivery', '1500 University City Blvd, Blacksburg, VA 24060',
         'Engagement party sign.'),
    (14, 5, CURDATE() - INTERVAL 35 DAY, CURDATE() - INTERVAL 15 DAY, 'Confirmed', 'Pickup',   NULL,
         'Pumpkin spice season banner.'),
    (15, 6, CURDATE() - INTERVAL 40 DAY, CURDATE() - INTERVAL 21 DAY, 'Confirmed', 'Pickup',   NULL,
         'Tailgate banner.'),
    (16, 4, CURDATE() - INTERVAL 45 DAY, CURDATE() - INTERVAL 28 DAY, 'Confirmed', 'Delivery', '88 Oak Ln, Christiansburg, VA 24073',
         'Gender reveal banner.'),
    (17, 1, CURDATE() - INTERVAL 60 DAY, CURDATE() - INTERVAL 40 DAY, 'Confirmed', 'Pickup',   NULL,
         'Etsy shop pop-up booth banner.');

-- ---------------------------------------------------------------------------
-- Banner items (one order has many items)
-- ---------------------------------------------------------------------------
INSERT INTO banner_items (order_id, width, height, unit, material, quantity, production_status, design_notes) VALUES
    -- Order 1: overdue, still in progress
    (1,  6.00,  3.00, 'ft', 'Vinyl',          1, 'In Production',             '"Congrats Class of 2026" in maroon and orange.'),
    (1, 24.00, 36.00, 'in', 'Foam board',     2, 'Queued',                    'Photo collage signs for the entry table.'),
    -- Order 2: due today, ready for delivery
    (2,  5.00,  2.50, 'ft', 'Vinyl',          1, 'Ready for Pickup/Delivery', '"Happy 30th Jordan!" gold lettering.'),
    -- Order 3: mixed progress across three items
    (3, 10.00,  3.00, 'ft', 'Mesh vinyl',     1, 'Completed',                 'Stage backdrop with club logo.'),
    (3,  4.00,  2.00, 'ft', 'Vinyl',          1, 'In Production',             'Table banner: "Hokie Dance Club".'),
    (3,  4.00,  2.00, 'ft', 'Vinyl',          1, 'Queued',                    'Table banner: "Spring Showcase 2026".'),
    -- Order 4
    (4,  6.00,  2.00, 'ft', 'Canvas',         1, 'Queued',                    'Pastel "Welcome Baby Luna" with clouds.'),
    (4, 18.00, 24.00, 'in', 'Cardstock',      4, 'Queued',                    'Small table signs: games, gifts, food, guestbook.'),
    -- Order 5
    (5,  8.00,  3.00, 'ft', 'Vinyl',          1, 'In Production',             '"Grand Opening" with the bakery logo.'),
    -- Order 6
    (6, 24.00, 36.00, 'in', 'Acrylic',        1, 'Queued',                    'Wedding welcome sign, white script on clear acrylic.'),
    -- Order 7
    (7,  6.00,  3.00, 'ft', 'Satin fabric',   1, 'Queued',                    '"Mis XV Anos" in pink and gold.'),
    -- Order 8: Draft, not in production yet
    (8,  5.00,  2.00, 'ft', 'Vinyl',          1, NULL,                        'League name and draft date. Design still being finalized.'),
    -- Order 9: Draft with two items
    (9,  3.00,  2.00, 'ft', 'Vinyl',          2, NULL,                        'Seasonal menu, fall theme.'),
    (9, 11.00, 17.00, 'in', 'Poster paper',   6, NULL,                        'Small counter signs.'),
    -- Order 10: finished order (history)
    (10, 6.00,  2.00, 'ft', 'Vinyl',          1, 'Completed',                 '"Happy Retirement Linda!"'),
    -- Order 11: cancelled order keeps its completed item
    (11, 4.00,  2.00, 'ft', 'Vinyl',          1, 'Completed',                 'Already picked up before the event was cancelled.'),
    (11, 6.00,  3.00, 'ft', 'Mesh vinyl',     1, 'Cancelled',                 'Never started.'),
    -- Orders 12-15: finished orders
    (12, 8.00,  3.00, 'ft', 'Vinyl',          1, 'Completed',                 'Club logo with "Fall Recital".'),
    (13, 18.00, 24.00, 'in', 'Foam board',    1, 'Completed',                 '"She said yes!" in gold script.'),
    (14, 6.00,  3.00, 'ft', 'Vinyl',          1, 'Completed',                 'Orange and brown fall theme.'),
    (14, 11.00, 17.00, 'in', 'Poster paper',  3, 'Completed',                 'Matching counter signs.'),
    (15, 8.00,  2.00, 'ft', 'Mesh vinyl',     1, 'Completed',                 '"Let\'s Go Hokies!" in maroon and orange.'),
    (16, 5.00,  2.00, 'ft', 'Vinyl',          1, 'Completed',                 'Pink and blue "Boy or Girl?".'),
    (17, 6.00,  2.00, 'ft', 'Canvas',         1, 'Completed',                 'Shop logo for the craft fair booth.');
