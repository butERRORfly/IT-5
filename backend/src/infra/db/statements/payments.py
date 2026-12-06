from sqlalchemy import text


def select_confirmed_payment():
    return text("""
        SELECT id, rental_id, amount, status, receipt_file_url
        FROM payments
        WHERE rental_id = :rental_id AND status = 'confirmed'
        FOR UPDATE
    """)


def attach_receipt():
    return text("""
        UPDATE payments
        SET receipt_file_url = :file_key
        WHERE id = :payment_id AND status = 'confirmed' AND receipt_file_url IS NULL
        RETURNING id, rental_id, amount, status, receipt_file_url
    """)


def select_payment_with_receipt():
    return text("""
        SELECT id, rental_id, amount, status, receipt_file_url
        FROM payments
        WHERE id = :payment_id AND status = 'confirmed' AND receipt_file_url IS NOT NULL
    """)
