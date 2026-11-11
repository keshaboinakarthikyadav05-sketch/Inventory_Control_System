from database import create_tables
from auth import register_user,login_user
from inventory import add_item,view_all_items
from billing import sell_item
from alerts import check_low_stock

create_tables()

logged_in_user=None
while True:
    print("\n===INVENTORY CONTROL SYSTEM===\n")
    print("1.Register")
    print("2. Login")
    print("3. Add item")
    print("4. View inventory")
    print("5. Sell item")
    print("6. View Alerts")
    print("7. Exit")
    
    choice=input("Enter your choice: ")
    
    if choice=="1":
        username=input("Enter username:")
        password=input("Enter password:")
        
        result=register_user(username,password)
        print(result)
        
    elif choice=="2":
        username=input("Enter username:")
        password=input("Enter password:")
        user=login_user(username,password)
        
        if user:
            logged_in_user=user[0]
            print("Login Successful!")
        else:
            print("Invalild username or password")
    
    elif choice=="3":
        
        if logged_in_user is None:
            print("Please log in first")
            continue
        name = input("Enter item name:")
        category= input("Enter category:")
        
        try:
            quantity=int(input("Enter quantity:"))
            price=float(input("enter price:"))
            threshold=int(input("Enter minimum stock threshold:"))
            
            result=add_item(name,category,quantity,price,threshold)
            print(result)
        except ValueError:
            print("Please enter valid numers")
    elif choice=="4":
        items=view_all_items()
        print("\n==INVENTORY==")
        for item in items:
            print("ID: ",item[0],
                  "|Name: ",item[1],
                  "|Category: ",item[2],
                  "|Quantity: ",item[3],
                  "|Price",item[4],
                  "|Threshold: ",item[5])
    elif choice=="5":
        if logged_in_user is None:
            print("Log in first")
            continue
        try:
            item_id=int(input("Enter item ID: "))
            user_id=int(input("Enter user id: "))
            quantity=int(input("Enter quantity to sell: "))
            result=sell_item(item_id,quantity,user_id)
            
            print(result)
            
            low_stock=check_low_stock()
            for item in low_stock:
                print("Warning:Low stock-",
                      item[1],"|Quantity: "
                      ,item[3])
        except ValueError:
            print("Please enter valid numbers")
    elif choice=="6":
        low_stock=check_low_stock()
        if len(low_stock)==0:
            print("No low-stock items")
        else:
            print("\n==Low Stock Alerts==")
            for item in low_stock:
                print("Warning: ",item[1],
                      "| Quantity: ",item[3],
                      "| Threshold: ",item[5])
    elif choice=="7":
        print("Thank u for using inventory control system")
        break
    else:
        print("invalid choice. Please enter 1 to 7.")
            
        