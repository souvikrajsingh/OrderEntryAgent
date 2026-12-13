import os 
import psycopg
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv("DATABASE_URL")

def find_customer(email):
    # guardrails --  email can have capital letters, email field can be empty, email field might not have @
    email = (email or "").strip().lower()
    print(email)
    if "@" not in email:
        return {"found" : False , "error" : "Not a valid email id, Use the sender's email from the From line"} 
    
    with psycopg.connect(DB_URL) as conn:
        row = conn.execute("SELECT id, name, address FROM customers WHERE email = %s" , (email,)).fetchone()
    if row is None:
        return {"found" : False}
    return {"found" : True, "id": row[0] , "name": row[1] , "address" : row[2]}

def match_product(search_text):
    with psycopg.connect(DB_URL) as conn:
        rows = conn.execute("""SELECT id ,code, name, price, stock FROM products 
                            WHERE to_tsvector('english', name) @@ plainto_tsquery('english' , %s) 
                            OR code ILIKE %s """,  
                            (search_text , search_text),).fetchall()
    print("rows" , rows)
    matches = [{"id": row[0], "code": row[1], "name": row[2] , "price": row[3], "stock": row[4]} for row in rows]
    return {"count" : len(matches) , "matches" : matches}



def check_stock(product_id , quantity):
    with psycopg.connect(DB_URL) as conn:
        row = conn.execute("SELECT name, stock FROM products WHERE id = %s" , (product_id,)).fetchone()
    if row is None:
        return {"found" : False}

    name, stock = row
    return {
        "found" : True,
        "product" : name,
        "requested": quantity,
        "in_stock" : stock,
        "enough" : stock >= quantity,
    }

def create_order(customer_id, items, status):
    with psycopg.connect(DB_URL) as conn:
        customer = conn.execute(
                    "SELECT Id FROM customers WHERE Id = %s" , (customer_id,)).fetchone()
        if customer is None:
            return {"created" : False, "error" : f"No customer with this id {customer_id} . Do not create the order."}
        
        if not items:
            return {"created" : False, "error" : "No order items in this order. Do not create the order."} 
        
        order_id = conn.execute(
            "INSERT INTO orders(customer_id , status) VALUES (%s , %s) RETURNING id",
            (customer_id , status),
        ).fetchone()[0]

        for item in items:
            conn.execute(
                "INSERT INTO order_items (order_id, product_id, quantity) VALUES (%s , %s , %s)",
                (order_id ,item["product_id"], item["quantity"]),
            )
    return {
        "created" : True,
        "order_id" : order_id,
        "customer_id" : customer_id,
        "items" : items,
        "status" : status,
    }

TOOLS = [
    {
        "type" : "function",
        "function" : {
            "name" : "find_customer",
            "description" : "Look up a customer by the email address the order came from.",
            "parameters" : {
                "type" : "object",
                "properties": {
                    "email" : {"type" : "string" , "description" : "Sender's email address"}
                },
                "required" : ["email"],
            }
        }
    },
    {
        "type" : "function",
        "function" : {
            "name" : "match_product",
            "description" : "Search the product catalog by name or code. Return all matches. If more than one matches, the product is ambiguous.",
            "parameters" : {
                "type" : "object",
                "properties": {
                    "search_text" : {"type" : "string" , "description" : "Product name or code to search for as written in the email"}
                },
                "required" : ["search_text"],
            }
        }
    },
    {
        "type" : "function",
        "function" : {
            "name" : "check_stock",
            "description" : "Check whether there is enough stock of one product for the requested quantity.",
            "parameters" : {
                "type" : "object",
                "properties": {
                    "product_id" : {"type" : "integer", "description": "ID of the product to check"},
                    "quantity" : {"type" : "integer", "description": "Requested quantity to check against stock"}
                },
                "required" : ["product_id", "quantity"],
            }
        }
    },
    {
        "type" : "function",
        "function" : {
            "name" : "create_order",
            "description" : "Save the order. Use status 'draft_order' if everything is clear and in stock otherwise, 'flag_for_human'.",
            "parameters" : {
                "type" : "object",
                "properties": {
                    "customer_id": {"type": "integer",  'description': 'ID of the customer placing the order'},
                    'items': {'type': 'array', 'items': {'type': 'object', 'properties': {'product_id': {'type': 'integer'}, 'quantity': {'type': 'integer'}}, 'required': ['product_id', 'quantity']}, 'description': 'List of items in the order'},
                    'status': {'type': 'string', 'enum': ['draft_order', 'flag_for_human'], 'description': 'Status of the order'}
                },
                'required': ['customer_id', 'items', 'status']
            }
        }
    }
]
if __name__ == "__main__":
    # print(find_customer(' ravi@saktifab.in '))
    # print(find_customer('Ravi@SaktiFab.in'))
    # print(find_customer(''))
    print(match_product('HINGE'))

    # print(check_stock(1, 78)) #pass
    # print(check_stock(8, 78)) #fail
    # print(check_stock(1, 120)) #pass
    # print(check_stock(3, 120)) #fail


    # print(create_order(999,[{"product_id" : 1 , "quantity": 10}], "draft_order"))
    # print(create_order(1,[], "draft_order"))