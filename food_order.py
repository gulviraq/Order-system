import csv
import os
import uuid
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

APP_DIR = os.path.dirname(os.path.abspath(__file__))
MENU_FILE = os.path.join(APP_DIR, "food_menu.csv")
ORDERS_FILE = os.path.join(APP_DIR, "food_orders.csv")
ADDONS = {"Дополнительный сыр": 500, "Соус": 250, "Овощи": 300, "Мясо": 800, "Хлеб": 200}
STATUSES = ["Новый", "Готовится", "Готов", "Передан курьеру", "Доставлен", "Отменён"]
CATEGORIES = ["Горячие блюда", "Салаты", "Супы", "Напитки", "Десерты"]
DELIVERY_TYPES = ["Доставка курьером", "Самовывоз", "Заказ в заведении"]
PAYMENTS = ["Наличные", "Банковская карта", "Перевод", "Оплата при получении"]

DEFAULT_MENU = [
    {"name":"Плов с говядиной","category":"Горячие блюда","price":2800,"time":35,"available":True},
    {"name":"Курица с рисом","category":"Горячие блюда","price":2400,"time":25,"available":True},
    {"name":"Паста карбонара","category":"Горячие блюда","price":3200,"time":20,"available":True},
    {"name":"Бургер классический","category":"Горячие блюда","price":2900,"time":20,"available":True},
    {"name":"Пицца Маргарита","category":"Горячие блюда","price":3500,"time":30,"available":True},
    {"name":"Цезарь с курицей","category":"Салаты","price":2600,"time":15,"available":True},
    {"name":"Греческий салат","category":"Салаты","price":2200,"time":12,"available":True},
    {"name":"Овощной салат","category":"Салаты","price":1800,"time":10,"available":True},
    {"name":"Борщ","category":"Супы","price":1700,"time":25,"available":True},
    {"name":"Куриный суп","category":"Супы","price":1500,"time":20,"available":True},
    {"name":"Тыквенный крем-суп","category":"Супы","price":1900,"time":18,"available":True},
    {"name":"Кола","category":"Напитки","price":600,"time":2,"available":True},
    {"name":"Апельсиновый сок","category":"Напитки","price":900,"time":3,"available":True},
    {"name":"Чай","category":"Напитки","price":500,"time":5,"available":True},
    {"name":"Чизкейк","category":"Десерты","price":1400,"time":5,"available":True},
    {"name":"Шоколадный фондан","category":"Десерты","price":1600,"time":12,"available":True},
]

class FoodOrderApp:
    def __init__(self, root):
        self.root = root
        root.title("Система заказа еды")
        root.geometry("1250x850")
        root.minsize(900, 650)
        self.menu = []
        self.cart = []
        self.orders = []
        self.selected_menu = None
        self.editing_order_id = None
        self.load_data()
        self.build_ui()
        self.refresh_menu()
        self.refresh_cart()
        self.refresh_orders()
        self.update_totals()

    def build_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)
        self.root.rowconfigure(3, weight=1)

        top = ttk.Frame(self.root, padding=8)
        top.grid(row=0, column=0, sticky="ew")
        ttk.Label(top, text="СИСТЕМА ЗАКАЗА ЕДЫ", font=("Arial", 16, "bold")).pack(side="left")
        ttk.Label(top, text="Все цены указаны в тенге (₸)", foreground="#555").pack(side="right")

        main = ttk.Panedwindow(self.root, orient="horizontal")
        main.grid(row=1, column=0, sticky="nsew", padx=8, pady=4)
        menu_frame = ttk.LabelFrame(main, text="Меню блюд", padding=7)
        right_frame = ttk.Frame(main)
        main.add(menu_frame, weight=3)
        main.add(right_frame, weight=2)
        menu_frame.rowconfigure(2, weight=1)
        menu_frame.columnconfigure(0, weight=1)

        filters = ttk.Frame(menu_frame)
        filters.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        self.search_var = tk.StringVar()
        self.category_var = tk.StringVar(value="Все")
        self.max_price_var = tk.StringVar()
        self.available_only = tk.BooleanVar(value=False)
        ttk.Label(filters, text="Поиск:").grid(row=0, column=0, sticky="w")
        search = ttk.Entry(filters, textvariable=self.search_var, width=18)
        search.grid(row=0, column=1, padx=3)
        search.bind("<Return>", lambda _e: self.refresh_menu())
        ttk.Label(filters, text="Категория:").grid(row=0, column=2)
        ttk.Combobox(filters, textvariable=self.category_var, values=["Все"]+CATEGORIES,
                     state="readonly", width=15).grid(row=0, column=3, padx=3)
        ttk.Label(filters, text="Цена до:").grid(row=0, column=4)
        ttk.Entry(filters, textvariable=self.max_price_var, width=9).grid(row=0, column=5, padx=3)
        ttk.Checkbutton(filters, text="Только в наличии", variable=self.available_only).grid(row=1, column=0, columnspan=2, sticky="w", pady=4)
        ttk.Button(filters, text="Применить", command=self.refresh_menu).grid(row=1, column=3, padx=3)
        ttk.Button(filters, text="Показать всё", command=self.reset_menu_filters).grid(row=1, column=4, columnspan=2, padx=3)

        cols = ("name", "category", "price", "time", "available")
        self.menu_tree = ttk.Treeview(menu_frame, columns=cols, show="headings", selectmode="browse")
        for col, title, width in [
            ("name","Название",180),("category","Категория",130),("price","Цена, ₸",85),
            ("time","Время, мин.",90),("available","Наличие",85)]:
            self.menu_tree.heading(col, text=title)
            self.menu_tree.column(col, width=width, minwidth=55)
        menu_scroll = ttk.Scrollbar(menu_frame, orient="vertical", command=self.menu_tree.yview)
        self.menu_tree.configure(yscrollcommand=menu_scroll.set)
        self.menu_tree.grid(row=2, column=0, sticky="nsew")
        menu_scroll.grid(row=2, column=1, sticky="ns")
        self.menu_tree.tag_configure("unavailable", foreground="gray")
        self.menu_tree.bind("<<TreeviewSelect>>", self.on_menu_select)

        choose = ttk.LabelFrame(menu_frame, text="Параметры выбранного блюда", padding=7)
        choose.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.quantity_var = tk.StringVar(value="1")
        self.size_var = tk.StringVar(value="Стандартная")
        self.cooking_var = tk.StringVar()
        ttk.Label(choose, text="Порций:").grid(row=0, column=0, sticky="w")
        ttk.Entry(choose, textvariable=self.quantity_var, width=6).grid(row=0, column=1, padx=4)
        ttk.Label(choose, text="Размер:").grid(row=0, column=2)
        ttk.Combobox(choose, textvariable=self.size_var, values=["Стандартная","Большая"],
                     state="readonly", width=13).grid(row=0, column=3, padx=4)
        ttk.Label(choose, text="Пожелания:").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(choose, textvariable=self.cooking_var, width=42).grid(row=1, column=1, columnspan=3, sticky="ew", padx=4)
        self.addon_vars = {}
        for i, (name, price) in enumerate(ADDONS.items()):
            var = tk.BooleanVar(value=False)
            self.addon_vars[name] = var
            ttk.Checkbutton(choose, text=f"{name} (+{price} ₸)", variable=var).grid(
                row=2+i//3, column=i%3, sticky="w", padx=3, pady=2)
        ttk.Button(choose, text="Добавить в корзину", command=self.add_to_cart).grid(row=4, column=3, sticky="e", pady=5)

        right_frame.columnconfigure(0, weight=1)
        right_frame.rowconfigure(0, weight=1)
        cart_frame = ttk.LabelFrame(right_frame, text="Корзина", padding=7)
        cart_frame.grid(row=0, column=0, sticky="nsew")
        cart_frame.rowconfigure(0, weight=1)
        cart_frame.columnconfigure(0, weight=1)
        ccols = ("dish","qty","addons","unit","total")
        self.cart_tree = ttk.Treeview(cart_frame, columns=ccols, show="headings", height=9)
        for c,t,w in [("dish","Блюдо",130),("qty","Кол-во",55),("addons","Добавки",115),("unit","Цена/ед.",75),("total","Стоимость",85)]:
            self.cart_tree.heading(c,text=t); self.cart_tree.column(c,width=w,minwidth=45)
        cs = ttk.Scrollbar(cart_frame, orient="vertical", command=self.cart_tree.yview)
        self.cart_tree.configure(yscrollcommand=cs.set)
        self.cart_tree.grid(row=0,column=0,sticky="nsew"); cs.grid(row=0,column=1,sticky="ns")
        cbuttons = ttk.Frame(cart_frame); cbuttons.grid(row=1,column=0,columnspan=2,sticky="ew",pady=5)
        ttk.Button(cbuttons,text="Изменить количество",command=self.change_cart_quantity).pack(side="left",padx=2)
        ttk.Button(cbuttons,text="Удалить позицию",command=self.remove_cart_item).pack(side="left",padx=2)
        ttk.Button(cbuttons,text="Очистить корзину",command=self.clear_cart).pack(side="left",padx=2)

        checkout = ttk.LabelFrame(right_frame, text="Оформление заказа", padding=7)
        checkout.grid(row=1,column=0,sticky="ew",pady=(6,0))
        self.customer_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.address_var = tk.StringVar()
        self.delivery_var = tk.StringVar(value=DELIVERY_TYPES[0])
        self.payment_var = tk.StringVar(value=PAYMENTS[0])
        self.promo_var = tk.StringVar()
        for r,(label,var) in enumerate([("Ф. И. О. *",self.customer_var),("Телефон *",self.phone_var),
                                         ("Электронная почта",self.email_var),("Адрес доставки",self.address_var)]):
            ttk.Label(checkout,text=label).grid(row=r,column=0,sticky="w",pady=2)
            ttk.Entry(checkout,textvariable=var,width=28).grid(row=r,column=1,sticky="ew",padx=4,pady=2)
        ttk.Label(checkout,text="Комментарий:").grid(row=4,column=0,sticky="nw")
        self.comment_text=tk.Text(checkout,height=3,width=25,wrap="word")
        self.comment_text.grid(row=4,column=1,sticky="ew",padx=4,pady=3)
        ttk.Label(checkout,text="Получение:").grid(row=5,column=0,sticky="w")
        for i, val in enumerate(DELIVERY_TYPES):
            ttk.Radiobutton(checkout,text=val,variable=self.delivery_var,value=val,
                            command=self.update_totals).grid(row=5+i//2,column=1+i%2,sticky="w")
        ttk.Label(checkout,text="Оплата:").grid(row=7,column=0,sticky="w")
        ttk.Combobox(checkout,textvariable=self.payment_var,values=PAYMENTS,state="readonly").grid(row=7,column=1,sticky="ew",padx=4)
        ttk.Label(checkout,text="Промокод:").grid(row=8,column=0,sticky="w")
        promo_row=ttk.Frame(checkout); promo_row.grid(row=8,column=1,sticky="ew")
        ttk.Entry(promo_row,textvariable=self.promo_var,width=14).pack(side="left")
        ttk.Button(promo_row,text="Применить",command=self.apply_promo).pack(side="left",padx=4)
        self.promo_message=ttk.Label(checkout,text="")
        self.promo_message.grid(row=9,column=0,columnspan=2,sticky="w")
        self.totals_label=ttk.Label(checkout,text="",justify="left")
        self.totals_label.grid(row=10,column=0,columnspan=2,sticky="w",pady=5)
        ttk.Button(checkout,text="Оформить заказ",command=self.place_order).grid(row=11,column=0,columnspan=2,sticky="ew",pady=4)

        orders_frame=ttk.LabelFrame(self.root,text="Оформленные заказы",padding=7)
        orders_frame.grid(row=2,column=0,sticky="nsew",padx=8,pady=4)
        orders_frame.rowconfigure(0,weight=1); orders_frame.columnconfigure(0,weight=1)
        ocols=("number","customer","composition","delivery","payment","total","status")
        self.orders_tree=ttk.Treeview(orders_frame,columns=ocols,show="headings",height=6)
        for c,t,w in [("number","Номер",110),("customer","Клиент",150),("composition","Состав заказа",300),
                      ("delivery","Получение",140),("payment","Оплата",130),("total","Сумма, ₸",100),("status","Статус",130)]:
            self.orders_tree.heading(c,text=t); self.orders_tree.column(c,width=w,minwidth=55)
        oy=ttk.Scrollbar(orders_frame,orient="vertical",command=self.orders_tree.yview)
        ox=ttk.Scrollbar(orders_frame,orient="horizontal",command=self.orders_tree.xview)
        self.orders_tree.configure(yscrollcommand=oy.set,xscrollcommand=ox.set)
        self.orders_tree.grid(row=0,column=0,sticky="nsew"); oy.grid(row=0,column=1,sticky="ns"); ox.grid(row=1,column=0,sticky="ew")
        ob=ttk.Frame(orders_frame); ob.grid(row=2,column=0,columnspan=2,sticky="ew",pady=4)
        ttk.Label(ob,text="Новый статус:").pack(side="left")
        self.status_var=tk.StringVar(value=STATUSES[0])
        ttk.Combobox(ob,textvariable=self.status_var,values=STATUSES,state="readonly",width=18).pack(side="left",padx=3)
        ttk.Button(ob,text="Изменить статус",command=self.change_status).pack(side="left",padx=3)
        ttk.Button(ob,text="Подробности / чек",command=self.order_details).pack(side="left",padx=3)
        ttk.Button(ob,text="Изменить заказ",command=self.edit_order).pack(side="left",padx=3)
        ttk.Button(ob,text="Отменить заказ",command=self.cancel_order).pack(side="left",padx=3)
        ttk.Button(ob,text="Удалить запись",command=self.delete_order).pack(side="left",padx=3)
        ttk.Button(ob,text="Очистить форму",command=self.clear_customer_form).pack(side="left",padx=3)

    def refresh_menu(self):
        self.menu_tree.delete(*self.menu_tree.get_children())
        query=self.search_var.get().strip().lower()
        category=self.category_var.get()
        try:
            max_price=float(self.max_price_var.get().replace(",",".")) if self.max_price_var.get().strip() else None
            if max_price is not None and max_price < 0: raise ValueError
        except ValueError:
            messagebox.showerror("Фильтр","Максимальная цена должна быть неотрицательным числом.")
            return
        for i,d in enumerate(self.menu):
            if query and query not in d["name"].lower(): continue
            if category!="Все" and d["category"]!=category: continue
            if max_price is not None and d["price"]>max_price: continue
            if self.available_only.get() and not d["available"]: continue
            self.menu_tree.insert("","end",iid=str(i),values=(d["name"],d["category"],d["price"],d["time"],
                                     "Есть" if d["available"] else "Нет"),
                                  tags=() if d["available"] else ("unavailable",))

    def reset_menu_filters(self):
        self.search_var.set(""); self.category_var.set("Все"); self.max_price_var.set(""); self.available_only.set(False)
        self.refresh_menu()

    def on_menu_select(self,_event=None):
        sel=self.menu_tree.selection()
        self.selected_menu=int(sel[0]) if sel else None

    def add_to_cart(self):
        sel=self.menu_tree.selection()
        if not sel:
            messagebox.showerror("Выбор блюда","Выберите блюдо в меню."); return
        dish=self.menu[int(sel[0])]
        if not dish["available"]:
            messagebox.showerror("Нет в наличии","Это блюдо сейчас недоступно."); return
        try:
            qty=int(self.quantity_var.get())
            if qty<=0: raise ValueError
        except ValueError:
            messagebox.showerror("Количество","Количество порций должно быть положительным целым числом."); return
        addons=[(n,p) for n,p in ADDONS.items() if self.addon_vars[n].get()]
        addon_price=sum(p for _,p in addons)
        size=self.size_var.get()
        size_extra=700 if size=="Большая" else 0
        unit=dish["price"]+addon_price+size_extra
        wishes=self.cooking_var.get().strip()
        key=(dish["name"],tuple(addons),size,wishes)
        existing=next((x for x in self.cart if x["key"]==key),None)
        if existing: existing["qty"]+=qty
        else:
            self.cart.append({"key":key,"name":dish["name"],"qty":qty,"addons":addons,
                              "size":size,"wishes":wishes,"base_price":dish["price"],
                              "unit_price":unit,"total":unit*qty})
        self.refresh_cart(); self.update_totals()

    def refresh_cart(self):
        self.cart_tree.delete(*self.cart_tree.get_children())
        for i,x in enumerate(self.cart):
            addons=", ".join(n for n,_ in x["addons"]) or "—"
            self.cart_tree.insert("","end",iid=str(i),values=(x["name"],x["qty"],addons,
                                  f'{x["unit_price"]:,}',f'{x["unit_price"]*x["qty"]:,}'))

    def change_cart_quantity(self):
        sel=self.cart_tree.selection()
        if not sel: messagebox.showerror("Корзина","Выберите позицию."); return
        i=int(sel[0]); current=self.cart[i]["qty"]
        from tkinter.simpledialog import askinteger
        qty=askinteger("Количество", "Введите новое количество порций:", initialvalue=current, minvalue=1, parent=self.root)
        if qty is None: return
        self.cart[i]["qty"]=qty
        self.refresh_cart(); self.update_totals()

    def remove_cart_item(self):
        sel=self.cart_tree.selection()
        if not sel: messagebox.showerror("Корзина","Выберите позицию."); return
        del self.cart[int(sel[0])]
        self.refresh_cart(); self.update_totals()

    def clear_cart(self):
        if not self.cart: return
        if messagebox.askyesno("Подтверждение","Очистить всю корзину?"):
            self.cart.clear(); self.refresh_cart(); self.update_totals()

    def calculate(self):
        dishes=sum(x["base_price"]*x["qty"] for x in self.cart)
        addons=sum((x["unit_price"]-x["base_price"])*x["qty"] for x in self.cart)
        subtotal=dishes+addons
        rate=0.10 if subtotal>=20000 else (0.05 if subtotal>=10000 else 0)
        delivery=1000 if self.delivery_var.get()=="Доставка курьером" else 0
        promo=self.promo_var.get().strip().upper()=="STUDENT"
        discount=subtotal*rate
        if promo: discount+=subtotal*0.05
        total=max(0,subtotal+delivery-discount)
        return dishes,addons,delivery,discount,total,rate,promo

    def update_totals(self):
        if not hasattr(self,"totals_label"): return
        dishes,addons,delivery,discount,total,rate,promo=self.calculate()
        self.totals_label.config(text=(f"Блюда: {dishes:,.0f} ₸   Добавки: {addons:,.0f} ₸\\n"
            f"Доставка: {delivery:,.0f} ₸   Скидка: {discount:,.0f} ₸\\nИТОГО: {total:,.0f} ₸"))

    def apply_promo(self):
        code=self.promo_var.get().strip().upper()
        if not code:
            self.promo_message.config(text="Введите промокод."); return
        if code=="STUDENT":
            self.promo_message.config(text="Промокод STUDENT применён: дополнительная скидка 5%.")
        else:
            self.promo_message.config(text="Неверный промокод.",foreground="red")
        self.update_totals()

    def validate_customer(self):
        name=self.customer_var.get().strip()
        phone=self.phone_var.get().strip()
        if len(name.split())<2 or any(ch.isdigit() for ch in name):
            raise ValueError("Введите корректные Ф. И. О. (минимум имя и фамилию).")
        digits="".join(ch for ch in phone if ch.isdigit())
        if len(digits)<10:
            raise ValueError("Введите корректный номер телефона (не менее 10 цифр).")
        email=self.email_var.get().strip()
        if email and ("@" not in email or "." not in email.split("@")[-1]):
            raise ValueError("Проверьте адрес электронной почты.")
        if not self.cart: raise ValueError("Корзина пуста.")
        if self.delivery_var.get() not in DELIVERY_TYPES: raise ValueError("Выберите способ получения.")
        if self.payment_var.get() not in PAYMENTS: raise ValueError("Выберите способ оплаты.")
        if self.delivery_var.get()=="Доставка курьером" and not self.address_var.get().strip():
            raise ValueError("Для курьерской доставки укажите адрес.")
        if self.promo_var.get().strip() and self.promo_var.get().strip().upper()!="STUDENT":
            raise ValueError("Промокод не распознан. Проверьте его или удалите.")
        return name,phone,email

    def place_order(self):
        try:
            name,phone,email=self.validate_customer()
        except ValueError as e:
            messagebox.showerror("Проверка данных",str(e)); return
        dishes,addons,delivery,discount,total,rate,promo=self.calculate()
        number=datetime.now().strftime("%y%m%d%H%M%S")+"-"+uuid.uuid4().hex[:4].upper()
        items=[dict(x) for x in self.cart]
        order={"number":number,"created":datetime.now().strftime("%d.%m.%Y %H:%M"),
               "customer":name,"phone":phone,"email":email,"address":self.address_var.get().strip(),
               "comment":self.comment_text.get("1.0","end").strip(),"delivery":self.delivery_var.get(),
               "payment":self.payment_var.get(),"items":items,"dishes":dishes,"addons_total":addons,
               "delivery_cost":delivery,"discount":discount,"total":total,"status":"Новый"}
        self.orders.append(order)
        self.save_data()
        self.refresh_orders()
        self.write_receipt(order)
        messagebox.showinfo("Заказ оформлен",f"Заказ № {number} успешно оформлен.\\nСумма: {total:,.0f} ₸")
        self.cart.clear(); self.refresh_cart(); self.clear_customer_form(); self.update_totals()

    def write_receipt(self,order):
        receipt_path=os.path.join(APP_DIR,f"Чек_{order['number']}.txt")
        lines=["ЭЛЕКТРОННЫЙ ЧЕК",f"Заказ: {order['number']}",f"Дата: {order['created']}",
               f"Клиент: {order['customer']}",f"Телефон: {order['phone']}",
               f"Получение: {order['delivery']}",f"Адрес: {order['address'] or '—'}",
               f"Оплата: {order['payment']}","", "СОСТАВ ЗАКАЗА"]
        for x in order["items"]:
            addon_text=", ".join(n for n,_ in x["addons"]) or "без добавок"
            lines.append(f"{x['name']} ({x['size']}) x{x['qty']} — {x['unit_price']*x['qty']:,.0f} ₸; {addon_text}")
            if x["wishes"]: lines.append("  Пожелания: "+x["wishes"])
        lines += ["",f"Блюда: {order['dishes']:,.0f} ₸",f"Добавки: {order['addons_total']:,.0f} ₸",
                  f"Доставка: {order['delivery_cost']:,.0f} ₸",f"Скидка: {order['discount']:,.0f} ₸",
                  f"ИТОГО: {order['total']:,.0f} ₸","Спасибо за заказ!"]
        try:
            with open(receipt_path,"w",encoding="utf-8") as f: f.write("\\n".join(lines))
        except OSError as e:
            messagebox.showerror("Чек",f"Не удалось сохранить чек: {e}")

    def refresh_orders(self):
        if not hasattr(self,"orders_tree"): return
        self.orders_tree.delete(*self.orders_tree.get_children())
        for o in self.orders:
            composition=", ".join(f"{x['name']} ×{x['qty']}" for x in o["items"])
            self.orders_tree.insert("","end",iid=o["number"],values=(o["number"],o["customer"],composition,
                o["delivery"],o["payment"],f"{o['total']:,.0f}",o["status"]))

    def selected_order(self):
        sel=self.orders_tree.selection()
        if not sel:
            messagebox.showerror("Заказы","Выберите заказ в таблице."); return None
        return next((o for o in self.orders if o["number"]==sel[0]),None)

    def change_status(self):
        o=self.selected_order()
        if not o:return
        o["status"]=self.status_var.get()
        self.save_data(); self.refresh_orders()

    def order_details(self):
        o=self.selected_order()
        if not o:return
        win=tk.Toplevel(self.root); win.title(f"Заказ {o['number']}"); win.geometry("560x520")
        text=tk.Text(win,wrap="word"); text.pack(fill="both",expand=True,padx=8,pady=8)
        lines=[f"ЗАКАЗ № {o['number']}",f"Дата: {o['created']}",f"Клиент: {o['customer']}",
               f"Телефон: {o['phone']}",f"Email: {o['email'] or '—'}",f"Адрес: {o['address'] or '—'}",
               f"Получение: {o['delivery']}",f"Оплата: {o['payment']}",f"Статус: {o['status']}","",
               "СОСТАВ:"]
        for x in o["items"]:
            lines.append(f"{x['name']} — {x['qty']} порц. × {x['unit_price']} ₸ = {x['unit_price']*x['qty']} ₸")
            lines.append("Добавки: "+(", ".join(n for n,_ in x["addons"]) or "нет"))
            lines.append("Размер: "+x["size"]+"; пожелания: "+(x["wishes"] or "—"))
        lines += ["",f"Блюда: {o['dishes']} ₸",f"Добавки: {o['addons_total']} ₸",
                  f"Доставка: {o['delivery_cost']} ₸",f"Скидка: {o['discount']} ₸",
                  f"ИТОГО: {o['total']} ₸","", "Комментарий: "+(o["comment"] or "—")]
        text.insert("1.0","\\n".join(lines)); text.config(state="disabled")
        ttk.Button(win,text="Сохранить электронный чек",command=lambda:self.write_receipt(o)).pack(pady=5)

    def edit_order(self):
        o=self.selected_order()
        if not o:return
        self.cart=[dict(x) for x in o["items"]]
        self.customer_var.set(o["customer"]); self.phone_var.set(o["phone"])
        self.email_var.set(o["email"]); self.address_var.set(o["address"])
        self.delivery_var.set(o["delivery"]); self.payment_var.set(o["payment"])
        self.comment_text.delete("1.0","end"); self.comment_text.insert("1.0",o["comment"])
        self.promo_var.set("")
        self.editing_order_id=o["number"]
        self.refresh_cart(); self.update_totals()
        messagebox.showinfo("Изменение заказа","Данные загружены в форму. Нажмите «Оформить заказ», чтобы создать обновлённый заказ. Старый заказ останется в истории.")

    def cancel_order(self):
        o=self.selected_order()
        if not o:return
        if messagebox.askyesno("Отмена заказа",f"Отменить заказ {o['number']}?"):
            o["status"]="Отменён"; self.save_data(); self.refresh_orders()

    def delete_order(self):
        o=self.selected_order()
        if not o:return
        if messagebox.askyesno("Удаление","Удалить запись о выбранном заказе?"):
            self.orders=[x for x in self.orders if x["number"]!=o["number"]]
            self.save_data(); self.refresh_orders()

    def clear_customer_form(self):
        for v in [self.customer_var,self.phone_var,self.email_var,self.address_var,self.promo_var]: v.set("")
        self.comment_text.delete("1.0","end")
        self.delivery_var.set(DELIVERY_TYPES[0]); self.payment_var.set(PAYMENTS[0])
        self.promo_message.config(text="")
        self.editing_order_id=None
        self.update_totals()

    def save_data(self):
        try:
            with open(MENU_FILE,"w",newline="",encoding="utf-8-sig") as f:
                w=csv.DictWriter(f,fieldnames=["name","category","price","time","available"])
                w.writeheader()
                for d in self.menu: w.writerow(d)
            with open(ORDERS_FILE,"w",newline="",encoding="utf-8-sig") as f:
                fields=["number","created","customer","phone","email","address","comment","delivery","payment",
                        "items","dishes","addons_total","delivery_cost","discount","total","status"]
                w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
                for o in self.orders:
                    row=dict(o); row["items"]=repr(o["items"]); w.writerow(row)
        except (OSError,csv.Error) as e:
            messagebox.showerror("Сохранение",f"Ошибка записи CSV: {e}")

    def load_data(self):
        try:
            if os.path.exists(MENU_FILE):
                with open(MENU_FILE,"r",newline="",encoding="utf-8-sig") as f:
                    self.menu=[]
                    for r in csv.DictReader(f):
                        self.menu.append({"name":r["name"],"category":r["category"],"price":int(r["price"]),
                                          "time":int(r["time"]),"available":r["available"].lower() in ("true","1","да")})
            else:
                self.menu=[dict(x) for x in DEFAULT_MENU]
            if os.path.exists(ORDERS_FILE):
                import ast
                with open(ORDERS_FILE,"r",newline="",encoding="utf-8-sig") as f:
                    self.orders=[]
                    for r in csv.DictReader(f):
                        r["items"]=ast.literal_eval(r["items"])
                        for k in ("dishes","addons_total","delivery_cost","discount","total"): r[k]=float(r[k])
                        self.orders.append(r)
        except (OSError,csv.Error,ValueError,KeyError,TypeError,SyntaxError) as e:
            messagebox.showwarning("Загрузка данных",f"Ошибка чтения сохранённых данных. Будут использованы стандартные данные меню и пустая история заказов.\\n{e}")
            self.menu=[dict(x) for x in DEFAULT_MENU]; self.orders=[]

def main():
    root=tk.Tk()
    app=FoodOrderApp(root)
    root.mainloop()

if __name__=="__main__":
    main()
