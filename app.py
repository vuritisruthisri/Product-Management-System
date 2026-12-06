import os
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-development-key")
# MySQL is the database specified in the PBL report.
# Example: mysql+pymysql://root:password@localhost/product_management
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:password@localhost/product_management"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False, default="Product Manager")


class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)


class Supplier(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30))
    email = db.Column(db.String(120))


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    category_id = db.Column(db.Integer, db.ForeignKey("category.id"))
    supplier_id = db.Column(db.Integer, db.ForeignKey("supplier.id"))
    price = db.Column(db.Float, nullable=False, default=0)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    reorder_level = db.Column(db.Integer, nullable=False, default=5)
    status = db.Column(db.String(20), nullable=False, default="Active")
    category = db.relationship("Category")
    supplier = db.relationship("Supplier")


class StockTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    movement_type = db.Column(db.String(10), nullable=False)  # IN or OUT
    quantity = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    product = db.relationship("Product")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if session.get("role") != "Administrator":
            flash("Administrator access is required.")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def index():
    return redirect(url_for("dashboard") if "user_id" in session else url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    # Demo registration: the first account should be created by the project team.
    if request.method == "POST":
        name = request.form["name"].strip()
        username = request.form["username"].strip()
        password = request.form["password"]
        if not name or not username or len(password) < 6:
            flash("Enter all fields; password must have at least 6 characters.")
        elif User.query.filter_by(username=username).first():
            flash("That username already exists.")
        else:
            user = User(name=name, username=username,
                        password_hash=generate_password_hash(password),
                        role="Administrator" if User.query.count() == 0 else "Product Manager")
            db.session.add(user)
            db.session.commit()
            flash("Account created. Please log in.")
            return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form["username"].strip()).first()
        if user and check_password_hash(user.password_hash, request.form["password"]):
            session.update(user_id=user.id, name=user.name, role=user.role)
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    products = Product.query.filter_by(status="Active").all()
    return render_template("dashboard.html", product_count=len(products),
                           low_stock=[p for p in products if p.quantity <= p.reorder_level],
                           stock_value=sum(p.quantity * p.price for p in products))


@app.route("/products")
@login_required
def products():
    term = request.args.get("q", "").strip()
    query = Product.query
    if term:
        query = query.filter(Product.name.ilike(f"%{term}%") | Product.sku.ilike(f"%{term}%"))
    return render_template("products.html", products=query.order_by(Product.name).all())


@app.route("/products/add", methods=["GET", "POST"])
@login_required
def add_product():
    if request.method == "POST":
        try:
            product = Product(
                sku=request.form["sku"].strip(), name=request.form["name"].strip(),
                description=request.form.get("description", ""),
                category_id=int(request.form["category_id"]) if request.form.get("category_id") else None,
                supplier_id=int(request.form["supplier_id"]) if request.form.get("supplier_id") else None,
                price=float(request.form["price"]), quantity=int(request.form["quantity"]),
                reorder_level=int(request.form["reorder_level"])
            )
            if not product.sku or not product.name or product.price < 0 or product.quantity < 0 or product.reorder_level < 0:
                raise ValueError()
            db.session.add(product)
            db.session.commit()
            flash("Product added.")
            return redirect(url_for("products"))
        except (ValueError, KeyError):
            db.session.rollback()
            flash("Check the fields. Price and quantities must be zero or greater; SKU must be unique.")
    return render_template("product_form.html", product=None,
                           categories=Category.query.all(), suppliers=Supplier.query.all())


@app.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@login_required
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    if request.method == "POST":
        try:
            product.name = request.form["name"].strip()
            product.description = request.form.get("description", "")
            product.category_id = int(request.form["category_id"]) if request.form.get("category_id") else None
            product.supplier_id = int(request.form["supplier_id"]) if request.form.get("supplier_id") else None
            product.price = float(request.form["price"])
            product.reorder_level = int(request.form["reorder_level"])
            if not product.name or product.price < 0 or product.reorder_level < 0:
                raise ValueError()
            db.session.commit()
            flash("Product updated.")
            return redirect(url_for("products"))
        except ValueError:
            db.session.rollback()
            flash("Enter valid product details.")
    return render_template("product_form.html", product=product,
                           categories=Category.query.all(), suppliers=Supplier.query.all())


@app.route("/products/<int:product_id>/deactivate", methods=["POST"])
@login_required
def deactivate_product(product_id):
    product = Product.query.get_or_404(product_id)
    product.status = "Inactive"
    db.session.commit()
    flash("Product deactivated.")
    return redirect(url_for("products"))


@app.route("/categories", methods=["GET", "POST"])
@login_required
def categories():
    if request.method == "POST":
        name = request.form["name"].strip()
        if name and not Category.query.filter_by(name=name).first():
            db.session.add(Category(name=name))
            db.session.commit()
        else:
            flash("Enter a category name that is not already used.")
    return render_template("categories.html", categories=Category.query.order_by(Category.name).all())


@app.route("/suppliers", methods=["GET", "POST"])
@login_required
def suppliers():
    if request.method == "POST":
        name = request.form["name"].strip()
        if name:
            db.session.add(Supplier(name=name, phone=request.form.get("phone"),
                                    email=request.form.get("email")))
            db.session.commit()
        else:
            flash("Supplier name is required.")
    return render_template("suppliers.html", suppliers=Supplier.query.order_by(Supplier.name).all())


@app.route("/stock", methods=["GET", "POST"])
@login_required
def stock():
    if request.method == "POST":
        product = Product.query.get_or_404(int(request.form["product_id"]))
        movement = request.form["movement_type"]
        quantity = int(request.form["quantity"])
        if quantity <= 0 or movement not in ("IN", "OUT"):
            flash("Enter a positive quantity and choose Stock In or Stock Out.")
        elif movement == "OUT" and quantity > product.quantity:
            flash("Not enough stock available.")
        else:
            product.quantity += quantity if movement == "IN" else -quantity
            db.session.add(StockTransaction(product=product, movement_type=movement,
                                            quantity=quantity, reason=request.form.get("reason", "")))
            db.session.commit()
            flash("Stock movement recorded.")
        return redirect(url_for("stock"))
    return render_template("stock.html", products=Product.query.filter_by(status="Active").all(),
                           transactions=StockTransaction.query.order_by(StockTransaction.created_at.desc()).limit(30).all())


@app.route("/reports")
@login_required
def reports():
    products = Product.query.filter_by(status="Active").all()
    return render_template("reports.html", products=products,
                           total_units=sum(p.quantity for p in products),
                           stock_value=sum(p.quantity * p.price for p in products),
                           low_stock=[p for p in products if p.quantity <= p.reorder_level])


@app.cli.command("init-db")
def init_db():
    """Create database tables. Run: flask --app app init-db"""
    db.create_all()
    print("Database tables created.")


if __name__ == "__main__":
    app.run(debug=True)
