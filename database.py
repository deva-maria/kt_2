import calendar
from datetime import date
from datetime import datetime

import pymysql

import config


def get_connection():
    connection = pymysql.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )
    return connection


def get_previous_month_range(calc_date=None):
    if calc_date is None:
        calc_date = date.today()
    first_day_current = calc_date.replace(day=1)
    if first_day_current.month == 1:
        prev_year = first_day_current.year - 1
        prev_month = 12
    else:
        prev_year = first_day_current.year
        prev_month = first_day_current.month - 1
    last_day_prev = calendar.monthrange(prev_year, prev_month)[1]
    start_date = datetime(prev_year, prev_month, 1, 0, 0, 0)
    end_date = datetime(prev_year, prev_month, last_day_prev, 23, 59, 59)
    return start_date, end_date


def calculate_price_with_discount(base_price, has_orders_previous_month):
    base_value = float(base_price)
    if has_orders_previous_month:
        return round(base_value, 2)
    discounted_value = base_value * 0.75
    return round(discounted_value, 2)


def authenticate_user(login):
    query = """
        SELECT u.user_id, u.login, u.last_name, u.first_name,
               u.middle_name, r.role_name
        FROM users u
        JOIN roles r ON u.role_id = r.role_id
        WHERE u.login = %s
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, (login.strip(),))
            user_row = cursor.fetchone()
        return user_row
    finally:
        connection.close()


def get_ordered_product_ids_in_previous_month(calc_date=None):
    start_date, end_date = get_previous_month_range(calc_date)
    query = """
        SELECT DISTINCT si.product_id
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.order_id
        JOIN stock_items si ON si.stock_item_id = oi.stock_item_id
        WHERE o.order_date BETWEEN %s AND %s
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, (start_date, end_date))
            rows = cursor.fetchall()
        ordered_ids = set()
        for row in rows:
            ordered_ids.add(row["product_id"])
        return ordered_ids
    finally:
        connection.close()


def get_all_categories():
    query = """
        SELECT category_id, category_name
        FROM categories
        ORDER BY category_name
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query)
            return cursor.fetchall()
    finally:
        connection.close()


def get_catalog_products(calc_date=None): # для проверки на дргой дате (calc_date=date(2026, 5, 15))
    ordered_prev_month = get_ordered_product_ids_in_previous_month(calc_date)
    query = """
        SELECT
            p.product_id,
            sc.category_id,
            c.category_name,
            m.manufacturer_name,
            p.product_name,
            p.image_path,
            p.description,
            p.composition,
            p.price,
            COALESCE(SUM(si.quantity_available), 0) AS total_quantity
        FROM products p
        JOIN subcategories sc ON p.subcategory_id = sc.subcategory_id
        JOIN categories c ON sc.category_id = c.category_id
        JOIN manufacturers m ON p.manufacturer_id = m.manufacturer_id
        LEFT JOIN stock_items si ON p.product_id = si.product_id
        GROUP BY p.product_id, sc.category_id, c.category_name,
                 m.manufacturer_name, p.product_name, p.image_path,
                 p.description, p.composition, p.price
        ORDER BY p.product_name
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query)
            products = cursor.fetchall()
        result = []
        for product in products:
            product_id = product["product_id"]
            total_qty = int(product["total_quantity"])
            has_orders = product_id in ordered_prev_month
            discounted_price = calculate_price_with_discount(
                product["price"], has_orders
            )
            if total_qty > 5:
                quantity_text = "много"
            else:
                quantity_text = "мало"
            product["total_quantity"] = total_qty
            product["quantity_text"] = quantity_text
            product["discounted_price"] = discounted_price
            product["is_low_stock"] = total_qty <= 3
            result.append(product)
        return result
    finally:
        connection.close()


def get_product_details(product_id, calc_date=None):
    ordered_prev_month = get_ordered_product_ids_in_previous_month(calc_date)
    query = """
        SELECT
            p.product_id,
            sc.category_id,
            c.category_name,
            m.manufacturer_name,
            p.product_name,
            p.image_path,
            p.description,
            p.composition,
            p.price,
            COALESCE(SUM(si.quantity_available), 0) AS total_quantity
        FROM products p
        JOIN subcategories sc ON p.subcategory_id = sc.subcategory_id
        JOIN categories c ON sc.category_id = c.category_id
        JOIN manufacturers m ON p.manufacturer_id = m.manufacturer_id
        LEFT JOIN stock_items si ON p.product_id = si.product_id
        WHERE p.product_id = %s
        GROUP BY p.product_id, sc.category_id, c.category_name,
                 m.manufacturer_name, p.product_name, p.image_path,
                 p.description, p.composition, p.price
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, (product_id,))
            product = cursor.fetchone()
        if product is None:
            return None
        has_orders = product["product_id"] in ordered_prev_month
        product["discounted_price"] = calculate_price_with_discount(
            product["price"], has_orders
        )
        product["total_quantity"] = int(product["total_quantity"])
        return product
    finally:
        connection.close()


def get_product_available_sizes(product_id):
    query = """
        SELECT si.stock_item_id, sz.size_value, si.quantity_available
        FROM stock_items si
        JOIN sizes sz ON si.size_id = sz.size_id
        WHERE si.product_id = %s AND si.quantity_available > 0
        ORDER BY sz.size_value
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, (product_id,))
            return cursor.fetchall()
    finally:
        connection.close()


def get_product_size_range(product_id):
    query = """
        SELECT MIN(sz.size_value) AS min_size, MAX(sz.size_value) AS max_size
        FROM stock_items si
        JOIN sizes sz ON si.size_id = sz.size_id
        WHERE si.product_id = %s
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, (product_id,))
            row = cursor.fetchone()
        if row is None or row["min_size"] is None:
            return "нет размеров в наличии"
        if row["min_size"] == row["max_size"]:
            return f"{row['min_size']}"
        return f"{row['min_size']} — {row['max_size']}"
    finally:
        connection.close()


def get_or_create_client_with_cursor(cursor, client_fio):
    parts = client_fio.strip().split()
    last_name = parts[0] if len(parts) > 0 else ""
    first_name = parts[1] if len(parts) > 1 else ""
    middle_name = " ".join(parts[2:]) if len(parts) > 2 else None
    select_query = """
        SELECT client_id
        FROM clients
        WHERE last_name = %s
          AND first_name = %s
          AND (middle_name = %s OR (middle_name IS NULL AND %s IS NULL))
    """
    cursor.execute(select_query, (last_name, first_name, middle_name, middle_name))
    existing = cursor.fetchone()
    if existing is not None:
        return existing["client_id"]
    insert_query = """
        INSERT INTO clients (last_name, first_name, middle_name)
        VALUES (%s, %s, %s)
    """
    cursor.execute(insert_query, (last_name, first_name, middle_name))
    return cursor.lastrowid


def create_order(client_fio, order_items_list, user_id=None):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            client_id = get_or_create_client_with_cursor(cursor, client_fio)
            cursor.execute(
                "SELECT COALESCE(MAX(order_number), 0) + 1 AS next_num FROM orders"
            )
            next_number_row = cursor.fetchone()
            next_order_number = next_number_row["next_num"]
            order_date = datetime.now()
            order_insert = """
                INSERT INTO orders (order_number, order_date, client_id, created_by_user_id)
                VALUES (%s, %s, %s, %s)
            """
            cursor.execute(
                order_insert,
                (next_order_number, order_date, client_id, user_id),
            )
            order_id = cursor.lastrowid
            item_insert = """
                INSERT INTO order_items (order_id, stock_item_id, quantity, unit_price)
                VALUES (%s, %s, %s, %s)
            """
            stock_update = """
                UPDATE stock_items
                SET quantity_available = quantity_available - %s
                WHERE stock_item_id = %s AND quantity_available >= %s
            """
            for item in order_items_list:
                stock_item_id = item["stock_item_id"]
                quantity = item["quantity"]
                cursor.execute(stock_update, (quantity, stock_item_id, quantity))
                if cursor.rowcount == 0:
                    raise ValueError(
                        "Недостаточно товара на складе для выбранной позиции."
                    )
                cursor.execute(
                    item_insert,
                    (
                        order_id,
                        stock_item_id,
                        quantity,
                        item["unit_price"],
                    ),
                )
        connection.commit()
        return order_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_orders_summary():
    query = """
        SELECT
            o.order_id,
            o.order_number,
            o.order_date,
            CONCAT_WS(' ', cl.last_name, cl.first_name, COALESCE(cl.middle_name, '')) AS client_fio,
            COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS total_sum
        FROM orders o
        JOIN clients cl ON o.client_id = cl.client_id
        LEFT JOIN order_items oi ON o.order_id = o.order_id
        GROUP BY o.order_id, o.order_number, o.order_date,
                 cl.last_name, cl.first_name, cl.middle_name
        ORDER BY o.order_number
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query)
            return cursor.fetchall()
    finally:
        connection.close()


def get_order_items(order_id):
    query = """
        SELECT
            oi.order_item_id,
            oi.stock_item_id,
            p.product_id,
            p.product_name,
            m.manufacturer_name,
            sz.size_value,
            oi.quantity,
            oi.unit_price,
            (oi.quantity * oi.unit_price) AS line_total
        FROM order_items oi
        JOIN stock_items si ON oi.stock_item_id = si.stock_item_id
        JOIN products p ON si.product_id = p.product_id
        JOIN manufacturers m ON p.manufacturer_id = m.manufacturer_id
        JOIN sizes sz ON si.size_id = sz.size_id
        WHERE oi.order_id = %s
        ORDER BY oi.order_item_id
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, (order_id,))
            return cursor.fetchall()
    finally:
        connection.close()


def delete_order_by_id(order_id):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            # Возвращаем остатки на склад перед удалением заказа.
            cursor.execute(
                "SELECT stock_item_id, quantity FROM order_items WHERE order_id = %s",
                (order_id,),
            )
            items = cursor.fetchall()
            stock_restore = """
                UPDATE stock_items
                SET quantity_available = quantity_available + %s
                WHERE stock_item_id = %s
            """
            for item in items:
                cursor.execute(
                    stock_restore,
                    (item["quantity"], item["stock_item_id"]),
                )
            cursor.execute("DELETE FROM orders WHERE order_id = %s", (order_id,))
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_all_stock_items_for_edit(calc_date=None):
    ordered_prev_month = get_ordered_product_ids_in_previous_month(calc_date)
    query = """
        SELECT
            si.stock_item_id,
            p.product_id,
            p.product_name,
            m.manufacturer_name,
            sz.size_value,
            si.quantity_available,
            p.price
        FROM stock_items si
        JOIN products p ON si.product_id = p.product_id
        JOIN manufacturers m ON p.manufacturer_id = m.manufacturer_id
        JOIN sizes sz ON si.size_id = sz.size_id
        WHERE si.quantity_available > 0
        ORDER BY p.product_name, sz.size_value
    """
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()
        result = []
        for row in rows:
            has_orders = row["product_id"] in ordered_prev_month
            row["discounted_price"] = calculate_price_with_discount(
                row["price"], has_orders
            )
            result.append(row)
        return result
    finally:
        connection.close()


def update_order_details(order_id, client_fio, new_items_list, user_id=None):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            client_id = get_or_create_client_with_cursor(cursor, client_fio)
            # Восстанавливаем остатки по старым позициям заказа.
            cursor.execute(
                "SELECT stock_item_id, quantity FROM order_items WHERE order_id = %s",
                (order_id,),
            )
            old_items = cursor.fetchall()
            stock_restore = """
                UPDATE stock_items
                SET quantity_available = quantity_available + %s
                WHERE stock_item_id = %s
            """
            for old_item in old_items:
                cursor.execute(
                    stock_restore,
                    (old_item["quantity"], old_item["stock_item_id"]),
                )
            cursor.execute("DELETE FROM order_items WHERE order_id = %s", (order_id,))
            cursor.execute(
                "UPDATE orders SET client_id = %s, created_by_user_id = COALESCE(%s, created_by_user_id) WHERE order_id = %s",
                (client_id, user_id, order_id),
            )
            item_insert = """
                INSERT INTO order_items (order_id, stock_item_id, quantity, unit_price)
                VALUES (%s, %s, %s, %s)
            """
            stock_deduct = """
                UPDATE stock_items
                SET quantity_available = quantity_available - %s
                WHERE stock_item_id = %s AND quantity_available >= %s
            """
            for item in new_items_list:
                stock_item_id = item["stock_item_id"]
                quantity = item["quantity"]
                cursor.execute(stock_deduct, (quantity, stock_item_id, quantity))
                if cursor.rowcount == 0:
                    raise ValueError(
                        "Недостаточно товара на складе при сохранении изменений заказа."
                    )
                cursor.execute(
                    item_insert,
                    (
                        order_id,
                        stock_item_id,
                        quantity,
                        item["unit_price"],
                    ),
                )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()