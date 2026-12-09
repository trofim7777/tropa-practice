-- Применять к копии рабочей базы или к базе после импорта tropa.sql.
-- SQLite CLI: sqlite3 -bail working.sqlite3 < constraints.sql
PRAGMA foreign_keys = OFF;
BEGIN IMMEDIATE;

CREATE TABLE Users_new (
    user_id INTEGER PRIMARY KEY,
    last_name TEXT,
    first_name TEXT,
    patronymic TEXT,
    login TEXT NOT NULL UNIQUE,
    role_id INTEGER REFERENCES Roles(role_id)
);
INSERT INTO Users_new SELECT * FROM Users;
DROP TABLE Users;
ALTER TABLE Users_new RENAME TO Users;

CREATE TABLE Products_new (
    product_id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    product_name TEXT,
    subcategory_id INTEGER REFERENCES Subcategories(subcategory_id),
    manufacturer_id INTEGER REFERENCES Manufacturers(manufacturer_id),
    image_path TEXT,
    description TEXT,
    material TEXT,
    base_price INTEGER
);
INSERT INTO Products_new SELECT * FROM Products;
DROP TABLE Products;
ALTER TABLE Products_new RENAME TO Products;

CREATE TABLE StockItems_new (
    stock_item_id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES Products(product_id),
    variant_id INTEGER NOT NULL REFERENCES Variants(variant_id),
    available_quantity INTEGER NOT NULL
        CHECK (typeof(available_quantity) = 'integer' AND available_quantity >= 0),
    UNIQUE (product_id, variant_id)
);
INSERT INTO StockItems_new SELECT * FROM StockItems;
DROP TABLE StockItems;
ALTER TABLE StockItems_new RENAME TO StockItems;

CREATE TABLE Orders_new (
    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_date TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES Users(user_id)
);
INSERT INTO Orders_new SELECT * FROM Orders;
DROP TABLE Orders;
ALTER TABLE Orders_new RENAME TO Orders;

CREATE TABLE OrderItems_new (
    order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES Orders(order_id),
    stock_item_id INTEGER NOT NULL REFERENCES StockItems(stock_item_id),
    quantity INTEGER NOT NULL CHECK (typeof(quantity) = 'integer' AND quantity > 0),
    unit_price INTEGER NOT NULL
);
INSERT INTO OrderItems_new SELECT * FROM OrderItems;
DROP TABLE OrderItems;
ALTER TABLE OrderItems_new RENAME TO OrderItems;

-- Проверить все ссылки перед сохранением новой схемы.
CREATE TEMP TABLE migration_check (broken_links INTEGER CHECK (broken_links = 0));
INSERT INTO migration_check SELECT count(*) FROM pragma_foreign_key_check;
DROP TABLE migration_check;

COMMIT;
PRAGMA foreign_keys = ON;
