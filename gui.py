import tkinter as tk
from tkinter import ttk, messagebox

from database import create_tables
from auth import register_user, login_user
from inventory import add_item, view_all_items
from billing import sell_item
from alerts import check_low_stock


# Create database tables when the application starts
create_tables()


class InventoryGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Inventory Control System")
        self.root.geometry("900x600")
        self.root.minsize(800, 500)

        self.logged_in_user = None
        self.current_frame = None

        self.show_login()

    def clear_window(self):
        """Remove the current screen."""
        if self.current_frame is not None:
            self.current_frame.destroy()

        self.current_frame = tk.Frame(self.root, bg="#f4f6f8")
        self.current_frame.pack(fill="both", expand=True)

    def make_title(self, text):
        tk.Label(
            self.current_frame,
            text=text,
            font=("Arial", 24, "bold"),
            bg="#f4f6f8",
            fg="#1f2937"
        ).pack(pady=(30, 20))

    def show_login(self):
        self.clear_window()
        self.make_title("Inventory Control System")

        card = tk.Frame(self.current_frame, bg="white", padx=35, pady=30)
        card.pack(pady=10)

        tk.Label(
            card, text="Login",
            font=("Arial", 18, "bold"),
            bg="white"
        ).grid(row=0, column=0, columnspan=2, pady=(0, 20))

        tk.Label(card, text="Username", bg="white").grid(
            row=1, column=0, sticky="w", pady=8
        )
        username_entry = tk.Entry(card, width=30)
        username_entry.grid(row=1, column=1, pady=8)

        tk.Label(card, text="Password", bg="white").grid(
            row=2, column=0, sticky="w", pady=8
        )
        password_entry = tk.Entry(card, width=30, show="*")
        password_entry.grid(row=2, column=1, pady=8)

        def handle_login():
            username = username_entry.get().strip()
            password = password_entry.get()

            if not username or not password:
                messagebox.showerror("Login Error", "Please enter username and password.")
                return

            result = login_user(username, password)

            # auth.py returns:
            # "Login Successful! User ID = <id>"
            if isinstance(result, str) and result.startswith("Login Successful! User ID ="):
                try:
                    self.logged_in_user = int(result.split("=")[-1].strip())
                except ValueError:
                    self.logged_in_user = None
                    messagebox.showerror("Login Error", "Could not read the user ID.")
                    return

                messagebox.showinfo("Success", result)
                self.show_dashboard()
            else:
                messagebox.showerror("Login Failed", result)

        def handle_register():
            username = username_entry.get().strip()
            password = password_entry.get()

            if not username or not password:
                messagebox.showerror(
                    "Registration Error",
                    "Please enter username and password."
                )
                return

            result = register_user(username, password)
            messagebox.showinfo("Registration", result)

        tk.Button(
            card, text="Login", width=18,
            command=handle_login
        ).grid(row=3, column=0, columnspan=2, pady=(20, 8))

        tk.Button(
            card, text="Register", width=18,
            command=handle_register
        ).grid(row=4, column=0, columnspan=2, pady=5)

        password_entry.bind("<Return>", lambda event: handle_login())

    def show_dashboard(self):
        self.clear_window()
        self.make_title("Inventory Dashboard")

        user_text = f"Logged-in User ID: {self.logged_in_user}"
        tk.Label(
            self.current_frame,
            text=user_text,
            font=("Arial", 11),
            bg="#f4f6f8"
        ).pack(pady=(0, 20))

        buttons_frame = tk.Frame(self.current_frame, bg="#f4f6f8")
        buttons_frame.pack()

        buttons = [
            ("Add Item", self.show_add_item),
            ("View Inventory", self.show_inventory),
            ("Sell Item", self.show_sell_item),
            ("Low Stock Alerts", self.show_alerts),
            ("Logout", self.logout),
        ]

        for index, (text, command) in enumerate(buttons):
            tk.Button(
                buttons_frame,
                text=text,
                width=25,
                height=2,
                command=command
            ).grid(
                row=index,
                column=0,
                padx=10,
                pady=8
            )

    def show_add_item(self):
        self.clear_window()
        self.make_title("Add New Item")

        form = tk.Frame(self.current_frame, bg="white", padx=30, pady=25)
        form.pack(pady=10)

        entries = {}

        fields = [
            ("Item Name", "name"),
            ("Category", "category"),
            ("Quantity", "quantity"),
            ("Price", "price"),
            ("Minimum Stock Threshold", "threshold"),
        ]

        for row, (label, key) in enumerate(fields):
            tk.Label(
                form, text=label, bg="white"
            ).grid(row=row, column=0, sticky="w", padx=10, pady=8)

            entry = tk.Entry(form, width=35)
            entry.grid(row=row, column=1, padx=10, pady=8)
            entries[key] = entry

        def submit_item():
            name = entries["name"].get().strip()
            category = entries["category"].get().strip()

            if not name or not category:
                messagebox.showerror(
                    "Input Error",
                    "Item name and category are required."
                )
                return

            try:
                quantity = int(entries["quantity"].get())
                price = float(entries["price"].get())
                threshold = int(entries["threshold"].get())

                if quantity < 0 or price < 0 or threshold < 0:
                    raise ValueError

            except ValueError:
                messagebox.showerror(
                    "Input Error",
                    "Quantity and threshold must be non-negative integers, "
                    "and price must be a non-negative number."
                )
                return

            result = add_item(
                name,
                category,
                quantity,
                price,
                threshold
            )

            messagebox.showinfo("Add Item", result)

            if "Successfully" in result:
                for entry in entries.values():
                    entry.delete(0, tk.END)

        tk.Button(
            form,
            text="Add Item",
            width=20,
            command=submit_item
        ).grid(row=len(fields), column=0, columnspan=2, pady=20)

        tk.Button(
            self.current_frame,
            text="Back to Dashboard",
            command=self.show_dashboard
        ).pack(pady=10)

    def show_inventory(self):
        self.clear_window()
        self.make_title("Inventory")

        table_frame = tk.Frame(self.current_frame)
        table_frame.pack(fill="both", expand=True, padx=25, pady=10)

        columns = ("ID", "Name", "Category", "Quantity", "Price", "Threshold")

        tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings"
        )

        for column in columns:
            tree.heading(column, text=column)
            tree.column(column, width=120, anchor="center")

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=tree.yview
        )
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        try:
            items = view_all_items()

            for item in items:
                tree.insert("", tk.END, values=item)

        except Exception as error:
            messagebox.showerror(
                "Inventory Error",
                f"Could not load inventory:\n{error}"
            )

        tk.Button(
            self.current_frame,
            text="Refresh",
            command=self.show_inventory
        ).pack(side="left", padx=20, pady=10)

        tk.Button(
            self.current_frame,
            text="Back to Dashboard",
            command=self.show_dashboard
        ).pack(side="right", padx=20, pady=10)

    def show_sell_item(self):
        self.clear_window()
        self.make_title("Sell Item")

        form = tk.Frame(self.current_frame, bg="white", padx=30, pady=25)
        form.pack(pady=10)

        tk.Label(form, text="Item ID", bg="white").grid(
            row=0, column=0, sticky="w", padx=10, pady=10
        )
        item_id_entry = tk.Entry(form, width=30)
        item_id_entry.grid(row=0, column=1, padx=10, pady=10)

        tk.Label(form, text="Quantity to Sell", bg="white").grid(
            row=1, column=0, sticky="w", padx=10, pady=10
        )
        quantity_entry = tk.Entry(form, width=30)
        quantity_entry.grid(row=1, column=1, padx=10, pady=10)

        def submit_sale():
            try:
                item_id = int(item_id_entry.get())
                quantity = int(quantity_entry.get())

                if item_id <= 0 or quantity <= 0:
                    raise ValueError

            except ValueError:
                messagebox.showerror(
                    "Input Error",
                    "Item ID and quantity must be positive integers."
                )
                return

            result = sell_item(
                item_id,
                quantity,
                self.logged_in_user
            )

            if result.startswith("Sale recorded"):
                messagebox.showinfo("Sale", result)

                low_stock = check_low_stock()

                if low_stock:
                    alert_text = "\n".join(
                        f"{item[1]} | Quantity: {item[3]} | Threshold: {item[5]}"
                        for item in low_stock
                    )

                    messagebox.showwarning(
                        "Low Stock Warning",
                        "The following items are at or below their threshold:\n\n"
                        + alert_text
                    )

                item_id_entry.delete(0, tk.END)
                quantity_entry.delete(0, tk.END)

            else:
                messagebox.showerror("Sale Error", result)

        tk.Button(
            form,
            text="Record Sale",
            width=20,
            command=submit_sale
        ).grid(row=2, column=0, columnspan=2, pady=20)

        tk.Button(
            self.current_frame,
            text="Back to Dashboard",
            command=self.show_dashboard
        ).pack(pady=10)

    def show_alerts(self):
        low_stock = check_low_stock()

        if not low_stock:
            messagebox.showinfo(
                "Low Stock Alerts",
                "No low-stock items."
            )
            return

        alert_text = "\n".join(
            f"ID: {item[0]} | {item[1]} | "
            f"Quantity: {item[3]} | Threshold: {item[5]}"
            for item in low_stock
        )

        messagebox.showwarning(
            "Low Stock Alerts",
            alert_text
        )

    def logout(self):
        self.logged_in_user = None
        self.show_login()


if __name__ == "__main__":
    root = tk.Tk()
    app = InventoryGUI(root)
    root.mainloop()
