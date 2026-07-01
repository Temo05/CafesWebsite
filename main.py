import datetime, os
from flask import Flask, render_template, request, url_for, redirect, abort
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Integer, String, Date, Boolean, DateTime, ForeignKey, Text, JSON, Float
from sqlalchemy.orm import DeclarativeBase, mapped_column, Mapped, relationship
from sqlalchemy.orm.attributes import flag_modified
from wtforms import StringField, PasswordField, URLField, EmailField, BooleanField, SubmitField, FloatField
from flask_login import UserMixin, login_user, current_user, logout_user, login_required, LoginManager
from flask_wtf import FlaskForm
from werkzeug.security import check_password_hash, generate_password_hash
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange
from sqlalchemy.exc import IntegrityError
from flask_admin import Admin, AdminIndexView
from flask_admin.contrib.sqla import ModelView
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())

class BaseClass(DeclarativeBase):
    pass

app = Flask(__name__)
app.secret_key = os.getenv('secret_key')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///cafes.db'
db = SQLAlchemy(model_class=BaseClass)
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id:Mapped[int] = mapped_column(Integer, primary_key=True)
    username:Mapped[str] = mapped_column(String, nullable=False)
    email:Mapped[str] = mapped_column(String, nullable=False, unique=True)
    password:Mapped[str] = mapped_column(String, nullable=False)
    cafe = relationship("Cafe", back_populates="author", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="author", cascade="all, delete-orphan")

class Cafe(db.Model):
    __tablename__ = 'cafes'

    id:Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    map_url: Mapped[str] = mapped_column(String, nullable=False)
    img_url: Mapped[str] = mapped_column(String, nullable=False)
    location: Mapped[str] = mapped_column(String, nullable=False)
    has_sockets: Mapped[bool] = mapped_column(Boolean, default=False)
    has_toilet: Mapped[bool] = mapped_column(Boolean, default=False)
    has_wifi: Mapped[bool] = mapped_column(Boolean, default=False)
    can_take_calls: Mapped[bool] = mapped_column(Boolean, default=False)
    seats: Mapped[str] = mapped_column(String, nullable=False)
    coffee_price: Mapped[float] = mapped_column(Float, nullable=False)
    added_time: Mapped[str] = mapped_column(String, nullable=False)
    location_city: Mapped[str] = mapped_column(String, nullable=False)
    likes: Mapped[list] = mapped_column(JSON, default=[])

    author_id:Mapped[int] = mapped_column(Integer, ForeignKey("users.id"))
    author = relationship("User", back_populates="cafe")
    comments = relationship("Comment", back_populates="cafe", cascade="all, delete-orphan")

class Comment(db.Model):
    __tablename__ = 'comments'

    id:Mapped[int] = mapped_column(Integer, primary_key=True)
    author_id:Mapped[int] = mapped_column(Integer, ForeignKey("users.id"))
    author = relationship("User", back_populates="comments")
    comment:Mapped[str] = mapped_column(String, nullable=False)
    added_time:Mapped[str] = mapped_column(String, nullable=False)
    cafe_id: Mapped[int] = mapped_column(Integer, ForeignKey("cafes.id"))
    cafe = relationship("Cafe", back_populates="comments")

    class MyAdminIndexView(AdminIndexView):
    def is_accessible(self):
        return current_user.is_authenticated and current_user.email == os.getenv('admin_mail')

    def inaccessible_callback(self, name, **kwargs):
        return abort(403)

admin = Admin(app, index_view=MyAdminIndexView())
admin.add_view(ModelView(User, db))
admin.add_view(ModelView(Comment, db))
admin.add_view(ModelView(Cafe, db))

class LoginForm(FlaskForm):
    email = StringField('ელ-ფოსტა', validators=[DataRequired(), Email()])
    password = PasswordField('პაროლი', validators=[DataRequired()])
    submit = SubmitField('შესვლა')

class RegisterForm(FlaskForm):
    username = StringField('მომხმარებლის სახელი', validators=[DataRequired()])
    email = StringField('ელ-ფოსტა', validators=[DataRequired(), Email()])
    password = PasswordField('პაროლი', validators=[DataRequired(), Length(min=8)])
    repeatPassword = PasswordField('პაროლი', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField("ანგარიშის შექმნა")


class cafeForm(FlaskForm):
    name = StringField('კაფის სახელი', validators=[DataRequired()])
    map_url = URLField('კაფის მაპზე ელ-მისამართი', validators=[DataRequired()])
    img_url = URLField("კაფის ფოტოს ელ-მისმართი", validators=[DataRequired()])
    location = StringField('კაფის ლოკაცია', validators=[DataRequired()])
    city = StringField('ქალაქი', validators=[DataRequired()])
    has_sockets = BooleanField('სატენები', default=False)
    has_toilets = BooleanField('ტუალეტი', default=False)
    has_wifi = BooleanField('ინტერნეტი', default=False)
    can_take_calls = BooleanField('ზარების მიღები მიმღებლობა', default=False)
    seats = StringField('ადგილების რაოდენობა მაგალითად(10-20)', validators=[DataRequired()])
    coffee_price = FloatField('ყავის ფასი ლარში', validators=[DataRequired(), NumberRange(1, 100000)])
    submit = SubmitField('კაფის დამატება')

class commentForm(FlaskForm):
    comment = StringField("", validators=[DataRequired(), Length(max=500)])
    submit = SubmitField("გაგზავნა")

try:
    with app.app_context():
        db.create_all()
except Exception as e:
    pass

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
@login_required
def index():
    city = request.args.get('city')
    sortedBy = request.args.get('sortedBy')
    filter = request.args.get('filter')
    page = request.args.get('page')
    items_per_page = 9

    if not page:
        page = 1
    if not sortedBy:
        sortedBy = 'newest'
    if not city:
        city = "თბილისი"
    cafes = Cafe.query.filter(Cafe.location_city == city)

    if filter == "mine":
        cafes = cafes.filter(Cafe.author_id == current_user.id)

    if sortedBy == "newest":
        cafes = cafes.all()[::-1]
    elif sortedBy == "oldest":
        cafes = cafes.all()
    elif sortedBy == "most-liked":
        cafes = cafes.order_by(Cafe.likes.asc()).all()
    elif sortedBy == "price-asc":
        cafes = cafes.order_by(Cafe.coffee_price.asc()).all()
    elif sortedBy == "price-desc":
        cafes = cafes.order_by(Cafe.coffee_price.desc()).all()

    if filter == "liked":
        cafes = [cafe for cafe in cafes if current_user.username in cafe.likes]

    cafes_to_show = cafes[(int(page) - 1) * items_per_page: int(page) * items_per_page]
    max_pages = len(cafes) // items_per_page + 1 if len(cafes) % items_per_page != 0 else len(cafes) // items_per_page

    return render_template('index.html', cafes=cafes, city=city, cafes_to_show=cafes_to_show, items_per_page=items_per_page, current_page = int(page), max_pages=max_pages)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    tab = request.args.get('tab')
    page = request.args.get('page')
    items_per_page = 6

    if not page:
        page = 1

    if tab == 'posts' or not tab or tab != 'comments':
        content = Cafe.query.filter(Cafe.author_id == current_user.id).all()[::-1]
        tab = 'posts'
    elif tab == 'comments':
        content = Comment.query.filter(Comment.author_id == current_user.id).all()[::-1]

    max_pages = len(content) // items_per_page + 1 if len(content) % items_per_page != 0 else len(
        content) // items_per_page
    content = content[(int(page) - 1) * items_per_page: int(page) * items_per_page]

    return render_template('profile.html', tab=tab, content=content, contents=content, max_pages=max_pages, current_page=int(page))

@app.route('/cities', methods=['GET', 'POST'])
@login_required
def cities():
    cafes = Cafe.query.all()
    cities = [cafe.location_city for cafe in cafes]
    cities_set = [(city, cities.count(city)) for city in list(set(cities))]
    page = request.args.get('page')
    items_per_page = 6

    if not page:
        page = 1

    cities_to_show = cities_set[(int(page) - 1) * items_per_page: int(page) * items_per_page]
    max_pages = len(cities_set) // items_per_page + 1 if len(cities_set) % items_per_page != 0 else len(cities_set) // items_per_page

    return render_template('cities.html', cities=cities_set, current_page=int(page), max_pages=max_pages, cities_to_show=cities_to_show)

@app.route('/cafe/<int:cafe_id>', methods=['GET', 'POST'])
def cafe(cafe_id):
    form = commentForm()
    cafe = Cafe.query.get(cafe_id)

    if form.validate_on_submit():
        try:
            new_comment = Comment(comment=form.comment.data, added_time=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), author_id=current_user.id , cafe_id=cafe_id)
            db.session.add(new_comment)
            db.session.commit()
        except Exception as e:
            print(e)
        else:
            return redirect(url_for('cafe', cafe_id=cafe_id))
    if not cafe:
        return redirect(url_for('index'))
    return render_template('cafe.html', cafe=cafe, form=form)

@app.route('/like/<int:cafe_id>')
@login_required
def like(cafe_id):
    cafe = Cafe.query.get_or_404(cafe_id)

    if current_user.username in cafe.likes:
        cafe.likes.remove(current_user.username)
    else:
        cafe.likes.append(current_user.username)
    flag_modified(cafe, "likes")
    db.session.commit()
    return redirect(url_for('cafe', cafe_id=cafe_id))

@app.route('/editcafe/<int:cafe_id>', methods=['GET', 'POST'])
@login_required
def editcafe(cafe_id):
    cafe = Cafe.query.get_or_404(cafe_id)
    if current_user.id == cafe.author_id:
        form = cafeForm(obj=cafe)
        if request.method == 'GET':
            form.has_toilets.data = cafe.has_toilet
            form.city.data = cafe.location_city

        errorMsg = None
        if form.validate_on_submit():
            try:
                form.populate_obj(cafe)
                cafe.has_toilet = form.has_toilets.data
                db.session.commit()
            except Exception as e:
                errorMsg = "Unexpected error Please Try Again"
            else:
                return redirect(url_for('cafe', cafe_id=cafe_id))
    else :
        return redirect(url_for('index'))
    return render_template('addcafes.html', cafe=cafe, form=form, errorMsg=errorMsg, url=url_for('editcafe', cafe_id=cafe_id))

@app.route('/addcafe', methods=['GET' ,'POST'])
@login_required
def addcafe():
    form = cafeForm()
    errMsg = None
    if form.validate_on_submit():
        try:
            new_cafe = Cafe(name=form.name.data, map_url=form.map_url.data, img_url=form.img_url.data, location=form.location.data, has_sockets=form.has_sockets.data, has_toilet=form.has_toilets.data, has_wifi=form.has_wifi.data, can_take_calls=form.can_take_calls.data, seats=form.seats.data, coffee_price=form.coffee_price.data, added_time=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), location_city=form.city.data, author_id=current_user.id)
            db.session.add(new_cafe)
            db.session.commit()
        except IntegrityError as e:
            errMsg = "მსგავსი კაფე უკვე არსებობს საიტზე"
        except Exception as e:
            print(e)
        else:
            return redirect(url_for('index'))

    elif 'coffee_price' in form.errors:
        errMsg = "ყავის ფასი უნდა იყოს რეალური რიცხვი"
    return render_template('addcafes.html', form=form, errMsg=errMsg, url=url_for('addcafe'))

@app.route('/deletecafe/<int:cafe_id>', methods=['GET', 'POST'])
@login_required
def deletecafe(cafe_id):
    cafe = Cafe.query.get_or_404(cafe_id)
    if cafe and current_user.id == cafe.author_id:
        try:
            db.session.delete(cafe)
            db.session.commit()
        except Exception as e:
            raise e
    return redirect(url_for('index'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    errMsg = None
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if form.validate_on_submit():
        user = db.session.execute(db.select(User).where(User.email == form.email.data)).scalar()
        if user:
            if check_password_hash(user.password, form.password.data):
                login_user(user)
                return redirect("/")
            else:
                errMsg = "პაროლი არასწორია"
        else:
            errMsg = "მსგავსი მეილით მომხმარებელი არ არსებობს"
    return render_template("login.html", form=form, errMsg=errMsg)

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    errMsg = None
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if form.validate_on_submit():
        try:
            new_user = User(username=form.username.data, email=form.email.data, password=generate_password_hash(password=form.password.data, method='pbkdf2:sha256', salt_length=8))
            db.session.add(new_user)
            db.session.commit()
        except IntegrityError as e:
            errMsg = "მსგავსი ელ-ფოსტით ანგარიში უკვე არსებობს"
        except Exception as e:
            print(e)
        else:
            return redirect("/")
    elif form.password.data != form.repeatPassword.data:
        errMsg = "პაროლები არ ემთხვევა"
    return render_template("registration.html", errMsg=errMsg, form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect("/login")

if __name__ == '__main__':
    app.run(debug=True)