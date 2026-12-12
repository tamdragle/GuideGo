import os, secrets, hashlib, hmac, math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Header, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from .database import Base, engine, SessionLocal
from .models import User, Guide, Experience, Booking, Session as AuthSession, Review

ROOT=Path(__file__).resolve().parent.parent
DEMO_SEED=os.getenv('DEMO_SEED','true').lower()=='true'

def hash_password(password: str):
    salt=secrets.token_bytes(16)
    iterations=310_000
    digest=hashlib.pbkdf2_hmac('sha256',password.encode(),salt,iterations)
    return f'pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}'

def check_password(password, stored):
    try:
        algo, it, salt, digest=stored.split('$')
        return algo=='pbkdf2_sha256' and hmac.compare_digest(hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),int(it)),bytes.fromhex(digest))
    except (ValueError, TypeError):return False

def get_db():
    with SessionLocal() as db:yield db

def auth_user(authorization: str | None=Header(default=None),db:Session=Depends(get_db)):
    if not authorization or not authorization.startswith('Bearer '):raise HTTPException(401,'Vui lòng đăng nhập')
    raw=authorization[7:]
    token_hash=hashlib.sha256(raw.encode()).hexdigest()
    s=db.scalar(select(AuthSession).where(AuthSession.token_hash==token_hash))
    if not s or s.expires_at.replace(tzinfo=timezone.utc)<datetime.now(timezone.utc):raise HTTPException(401,'Phiên đăng nhập đã hết hạn')
    user=db.get(User,s.user_id)
    if not user:raise HTTPException(401,'Tài khoản không tồn tại')
    return user

def token_for(user,db):
    raw=secrets.token_urlsafe(40)
    db.add(AuthSession(user_id=user.id,token_hash=hashlib.sha256(raw.encode()).hexdigest(),expires_at=datetime.now(timezone.utc)+timedelta(days=7)))
    db.commit()
    return {'token':raw,'user':user_out(user)}

def user_out(u):return {'id':u.id,'name':u.name,'email':u.email,'role':u.role}

def km(lat1,lng1,lat2,lng2):
    R=6371.0; p1,p2=map(math.radians,[lat1,lat2]);dp=math.radians(lat2-lat1);dl=math.radians(lng2-lng1)
    a=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return round(R*2*math.asin(math.sqrt(a)),1)

def guide_out(g,lat=None,lng=None,db=None):
    data={'id':g.id,'name':g.user.name,'bio':g.bio,'city':g.city,'country':g.country,'lat':g.lat,'lng':g.lng,'languages':g.languages.split(','),'rate_per_hour':g.rate_per_hour,'avatar_url':g.avatar_url,'verified':g.verified,'available_now':g.available_now,'is_demo':g.is_demo}
    if lat is not None and lng is not None:data['distance_km']=km(lat,lng,g.lat,g.lng)
    if db is not None:
        vals=db.execute(select(Review.rating).join(Booking,Review.booking_id==Booking.id).where(Booking.guide_id==g.id)).scalars().all()
        data['rating']=round(sum(vals)/len(vals),1) if vals else None
        data['reviews']=len(vals)
    return data

def booking_out(b):return {'id':b.id,'traveler_id':b.traveler_id,'guide_id':b.guide_id,'guide_name':b.guide.user.name,'traveler_name':b.traveler.name,'experience_id':b.experience_id,'experience_title':b.experience.title if b.experience else 'Hướng dẫn theo giờ','start_at':b.start_at.isoformat(),'end_at':b.end_at.isoformat(),'people':b.people,'note':b.note,'total_vnd':b.total_vnd,'status':b.status,'created_at':b.created_at.isoformat()}

def seed(db):
    if db.scalar(select(func.count(User.id)))>0:return
    dataset=[
        ('Minh Anh','Huế',16.4637,107.5909,'Tiếng Việt,English','Tôi yêu kiến trúc cung đình và những quán ăn đặc trưng xứ Huế.',180000,'Ẩm thực Huế về đêm','Food Tour',3,520000),
        ('Quốc Bảo','Đà Nẵng',16.0544,108.2022,'Tiếng Việt,English,한국어','Cùng khám phá biển, núi và những góc đẹp của Đà Nẵng.',220000,'Đà Nẵng theo cách của người bản địa','City Tour',4,820000),
        ('Ngọc Hà','Hội An',15.8801,108.3380,'Tiếng Việt,English,中文','Tôi thích phố cổ, nghề thủ công và chuyện kể Hội An.',200000,'Đi bộ phố cổ & làm đèn lồng','Culture',3,650000),
        ('Gia Huy','Quy Nhơn',13.7820,109.2196,'Tiếng Việt,English','Cùng khám phá biển Quy Nhơn và món ăn địa phương.',170000,'Quy Nhơn biển xanh','Adventure',4,680000),
        ('Thảo Vy','Đà Lạt',11.9404,108.4583,'Tiếng Việt,English','Dạo phố, uống cà phê và ngắm bình minh cùng tôi.',190000,'Đà Lạt cà phê & săn mây','Nature',3,570000),
        ('Hoàng Nam','Hà Nội',21.0285,105.8542,'Tiếng Việt,English,日本語','Khám phá Hà Nội qua câu chuyện lịch sử và những món ngon.',240000,'Phố cổ Hà Nội & ẩm thực','Food Tour',3,690000),
    ]
    for i,(name,city,lat,lng,langs,bio,rate,title,cat,duration,price) in enumerate(dataset):
        u=User(name=name,email=f'demo-guide-{i+1}@example.invalid',password_hash=hash_password(secrets.token_urlsafe(20)),role='guide')
        db.add(u);db.flush()
        g=Guide(user_id=u.id,bio=bio,city=city,lat=lat,lng=lng,languages=langs,rate_per_hour=rate,verified=False,available_now=i<3,is_demo=True)
        db.add(g);db.flush()
        db.add(Experience(guide_id=g.id,title=title,category=cat,description=bio,duration_hours=duration,price_vnd=price))
    db.commit()

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    if DEMO_SEED:
        with SessionLocal() as db:seed(db)
    yield

app=FastAPI(title='GuideGo API',version='0.1.0',lifespan=lifespan)
app.mount('/static',StaticFiles(directory=str(ROOT/'static')),name='static')

class AuthIn(BaseModel):
    email:EmailStr
    password:str=Field(min_length=8,max_length=128)
class RegisterIn(AuthIn):
    name:str=Field(min_length=2,max_length=120)
    role:str='traveler'
class GuideIn(BaseModel):
    city:str=Field(min_length=2,max_length=120)
    bio:str=Field(max_length=2000,default='')
    lat:float=Field(ge=-90,le=90)
    lng:float=Field(ge=-180,le=180)
    languages:str=Field(default='Tiếng Việt',max_length=250)
    rate_per_hour:int=Field(ge=50000,le=20000000)
    available_now:bool=False
class ExperienceIn(BaseModel):
    title:str=Field(min_length=5,max_length=200)
    description:str=Field(default='',max_length=3000)
    category:str=Field(default='Local Experience',max_length=60)
    duration_hours:int=Field(ge=1,le=24)
    price_vnd:int=Field(ge=50000,le=50000000)
class BookingIn(BaseModel):
    guide_id:int
    experience_id:int|None=None
    start_at:datetime
    people:int=Field(ge=1,le=20)
    note:str=Field(default='',max_length=1000)
class StatusIn(BaseModel):
    status:str
class ReviewIn(BaseModel):
    booking_id:int
    rating:int=Field(ge=1,le=5)
    comment:str=Field(default='',max_length=2000)

@app.get('/')
def index():return FileResponse(ROOT/'static'/'index.html')

@app.get('/api/health')
def health():return {'status':'ok','version':'0.1.0'}

@app.post('/api/auth/register',status_code=201)
def register(payload:RegisterIn,db:Session=Depends(get_db)):
    email=str(payload.email).lower()
    if payload.role not in ('traveler','guide'):raise HTTPException(400,'Vai trò không hợp lệ')
    if db.scalar(select(User).where(User.email==email)):raise HTTPException(409,'Email đã được đăng ký')
    u=User(name=payload.name.strip(),email=email,password_hash=hash_password(payload.password),role=payload.role)
    db.add(u);db.commit();db.refresh(u)
    return token_for(u,db)

@app.post('/api/auth/login')
def login(payload:AuthIn,db:Session=Depends(get_db)):
    u=db.scalar(select(User).where(User.email==str(payload.email).lower()))
    if not u or not check_password(payload.password,u.password_hash):raise HTTPException(401,'Email hoặc mật khẩu không đúng')
    return token_for(u,db)

@app.get('/api/me')
def me(u:User=Depends(auth_user)):return user_out(u)

@app.post('/api/auth/logout')
def logout(authorization:str|None=Header(default=None),db:Session=Depends(get_db),u:User=Depends(auth_user)):
    token_hash=hashlib.sha256(authorization[7:].encode()).hexdigest()
    s=db.scalar(select(AuthSession).where(AuthSession.token_hash==token_hash))
    if s:db.delete(s);db.commit()
    return {'ok':True}

@app.get('/api/guides')
def guides(city:str|None=None,language:str|None=None,available_now:bool|None=None,lat:float|None=Query(None,ge=-90,le=90),lng:float|None=Query(None,ge=-180,le=180),radius_km:float|None=Query(None,gt=0,le=20000),db:Session=Depends(get_db)):
    stmt=select(Guide).join(User)
    if city:stmt=stmt.where(Guide.city.ilike(f'%{city.strip()}%'))
    if language:stmt=stmt.where(Guide.languages.ilike(f'%{language.strip()}%'))
    if available_now is not None:stmt=stmt.where(Guide.available_now==available_now)
    items=[guide_out(g,lat,lng,db) for g in db.scalars(stmt).all()]
    if radius_km is not None and lat is not None and lng is not None:items=[g for g in items if g.get('distance_km',float('inf'))<=radius_km]
    items.sort(key=lambda g:g.get('distance_km',float('inf')) if lat is not None and lng is not None else g['id'])
    return items[:100]

@app.get('/api/guides/{guide_id}')
def guide_detail(guide_id:int,db:Session=Depends(get_db)):
    g=db.get(Guide,guide_id)
    if not g:raise HTTPException(404,'Không tìm thấy hướng dẫn viên')
    out=guide_out(g,db=db)
    out['experiences']=[{'id':e.id,'title':e.title,'description':e.description,'category':e.category,'duration_hours':e.duration_hours,'price_vnd':e.price_vnd} for e in db.scalars(select(Experience).where(Experience.guide_id==guide_id,Experience.active==True)).all()]
    return out

@app.put('/api/guide/profile')
def save_profile(payload:GuideIn,u:User=Depends(auth_user),db:Session=Depends(get_db)):
    if u.role!='guide':raise HTTPException(403,'Chỉ tài khoản Guide mới được tạo hồ sơ')
    g=db.scalar(select(Guide).where(Guide.user_id==u.id))
    if not g:g=Guide(user_id=u.id,**payload.model_dump());db.add(g)
    else:
        for key,val in payload.model_dump().items():setattr(g,key,val)
    db.commit();db.refresh(g)
    return guide_out(g,db=db)

@app.post('/api/guide/experiences',status_code=201)
def create_experience(payload:ExperienceIn,u:User=Depends(auth_user),db:Session=Depends(get_db)):
    g=db.scalar(select(Guide).where(Guide.user_id==u.id))
    if not g:raise HTTPException(403,'Vui lòng tạo hồ sơ Guide trước')
    e=Experience(guide_id=g.id,**payload.model_dump());db.add(e);db.commit();db.refresh(e)
    return {'id':e.id,'title':e.title}

@app.get('/api/guide/dashboard')
def guide_dashboard(u:User=Depends(auth_user),db:Session=Depends(get_db)):
    g=db.scalar(select(Guide).where(Guide.user_id==u.id))
    if not g:raise HTTPException(404,'Chưa có hồ sơ Guide')
    bs=db.scalars(select(Booking).where(Booking.guide_id==g.id).order_by(Booking.created_at.desc())).all()
    return {'guide':guide_out(g,db=db),'bookings':[booking_out(b) for b in bs]}

@app.post('/api/bookings',status_code=201)
def create_booking(payload:BookingIn,u:User=Depends(auth_user),db:Session=Depends(get_db)):
    if u.role!='traveler':raise HTTPException(403,'Chỉ tài khoản du khách mới được đặt lịch')
    g=db.get(Guide,payload.guide_id)
    if not g:raise HTTPException(404,'Không tìm thấy Guide')
    if g.is_demo:raise HTTPException(400,'Hồ sơ minh họa không nhận đặt lịch. Hãy chọn Guide đã đăng ký thật.')
    start=payload.start_at
    if start.tzinfo is None:raise HTTPException(400,'Thời gian phải có múi giờ, ví dụ +07:00')
    start=start.astimezone(timezone.utc).replace(tzinfo=None)
    if start<datetime.now(timezone.utc).replace(tzinfo=None)+timedelta(minutes=30):raise HTTPException(400,'Vui lòng đặt trước ít nhất 30 phút')
    if start>datetime.now(timezone.utc).replace(tzinfo=None)+timedelta(days=180):raise HTTPException(400,'Chỉ hỗ trợ đặt lịch trong 180 ngày tới')
    experience=None
    if payload.experience_id is not None:
        experience=db.get(Experience,payload.experience_id)
        if not experience or experience.guide_id!=g.id or not experience.active:raise HTTPException(400,'Trải nghiệm không hợp lệ')
    hours=experience.duration_hours if experience else 2
    end=start+timedelta(hours=hours)
    overlapping=db.scalar(select(Booking).where(Booking.guide_id==g.id,Booking.status.in_(['pending','confirmed']),Booking.start_at<end,Booking.end_at>start).limit(1))
    if overlapping:raise HTTPException(409,'Guide đã có lịch trong khung giờ này')
    price=experience.price_vnd if experience else g.rate_per_hour*hours
    b=Booking(traveler_id=u.id,guide_id=g.id,experience_id=experience.id if experience else None,start_at=start,end_at=end,people=payload.people,note=payload.note,total_vnd=price,status='pending')
    db.add(b);db.commit();db.refresh(b)
    return booking_out(b)

@app.get('/api/bookings/mine')
def my_bookings(u:User=Depends(auth_user),db:Session=Depends(get_db)):
    stmt=select(Booking).where(Booking.traveler_id==u.id) if u.role=='traveler' else select(Booking).join(Guide).where(Guide.user_id==u.id)
    return [booking_out(b) for b in db.scalars(stmt.order_by(Booking.created_at.desc())).all()]

@app.patch('/api/bookings/{booking_id}/status')
def change_status(booking_id:int,payload:StatusIn,u:User=Depends(auth_user),db:Session=Depends(get_db)):
    b=db.get(Booking,booking_id)
    if not b:raise HTTPException(404,'Không có booking')
    owner_guide=b.guide.user_id==u.id
    owner_traveler=b.traveler_id==u.id
    allowed={'pending':{'confirmed','declined','cancelled'},'confirmed':{'completed','cancelled'},'declined':set(),'cancelled':set(),'completed':set()}
    if payload.status not in allowed.get(b.status,set()):raise HTTPException(400,'Trạng thái chuyển không hợp lệ')
    if payload.status in ('confirmed','declined','completed') and not owner_guide:raise HTTPException(403,'Chỉ Guide được thao tác')
    if payload.status=='cancelled' and not (owner_guide or owner_traveler):raise HTTPException(403,'Không có quyền')
    if payload.status=='completed' and datetime.now(timezone.utc).replace(tzinfo=None)<b.end_at:raise HTTPException(400,'Chỉ đánh dấu hoàn tất sau khi tour kết thúc')
    b.status=payload.status;db.commit();return booking_out(b)

@app.post('/api/reviews',status_code=201)
def review(payload:ReviewIn,u:User=Depends(auth_user),db:Session=Depends(get_db)):
    b=db.get(Booking,payload.booking_id)
    if not b or b.traveler_id!=u.id or b.status!='completed':raise HTTPException(403,'Chỉ khách đã hoàn thành tour mới có thể đánh giá')
    if db.scalar(select(Review).where(Review.booking_id==b.id)):raise HTTPException(409,'Booking đã được đánh giá')
    r=Review(booking_id=b.id,rating=payload.rating,comment=payload.comment)
    db.add(r);db.commit();return {'ok':True}

# Community features: photo posts, likes, comments and follows.
from .models import SocialPost, PostImage, PostLike, PostComment, Follow
from fastapi import UploadFile, File
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.exc import IntegrityError
from io import BytesIO

UPLOAD_DIR=ROOT/'uploads'
UPLOAD_DIR.mkdir(parents=True,exist_ok=True)
app.mount('/uploads',StaticFiles(directory=str(UPLOAD_DIR)),name='uploads')

class PostIn(BaseModel):
    caption:str=Field(default='',max_length=2200)
    location:str=Field(default='',max_length=160)
    image_urls:list[str]=Field(default_factory=list,max_length=6)

class CommentIn(BaseModel):
    body:str=Field(min_length=1,max_length=500)

def post_out(p,db,viewer_id=None):
    images=db.scalars(select(PostImage.url).where(PostImage.post_id==p.id).order_by(PostImage.id)).all()
    likes=db.scalar(select(func.count(PostLike.id)).where(PostLike.post_id==p.id))
    comments=db.scalar(select(func.count(PostComment.id)).where(PostComment.post_id==p.id))
    liked=bool(viewer_id and db.scalar(select(PostLike.id).where(PostLike.post_id==p.id,PostLike.user_id==viewer_id)))
    return {'id':p.id,'user_id':p.user_id,'author':p.author.name,'is_guide':p.author.role=='guide',
            'caption':p.caption,'location':p.location,'images':images,'created_at':p.created_at.isoformat(),
            'likes':likes,'comments':comments,'liked':liked, 'guide_id':(db.scalar(select(Guide.id).where(Guide.user_id==p.user_id)) if p.author.role=='guide' else None)}

@app.get('/community')
def community_page():return FileResponse(ROOT/'static'/'community.html')

@app.post('/api/community/upload')
async def upload_post_photo(file:UploadFile=File(...),u:User=Depends(auth_user)):
    if file.content_type not in ('image/jpeg','image/png','image/webp'):
        raise HTTPException(400,'Chỉ chấp nhận ảnh JPG, PNG hoặc WebP')
    content=await file.read(6*1024*1024)
    if len(content)>6*1024*1024:raise HTTPException(413,'Ảnh vượt quá 6MB')
    try:
        image=Image.open(BytesIO(content))
        if image.format not in ('JPEG','PNG','WEBP'):raise ValueError('Invalid format')
        if image.width*image.height>28_000_000:raise ValueError('Too many pixels')
        image=ImageOps.exif_transpose(image)
        image.thumbnail((1800,1800))
        if image.mode not in ('RGB','L'):image=image.convert('RGB')
        if image.mode=='L':image=image.convert('RGB')
        key=secrets.token_hex(20)+'.webp'
        image.save(UPLOAD_DIR/key,'WEBP',quality=84,method=4)
    except (UnidentifiedImageError,OSError,ValueError,Image.DecompressionBombError):
        raise HTTPException(400,'Tệp ảnh không hợp lệ')
    return {'url':'/uploads/'+key}

@app.post('/api/community/posts',status_code=201)
def create_post(data:PostIn,u:User=Depends(auth_user),db:Session=Depends(get_db)):
    if not data.caption.strip() and not data.image_urls:raise HTTPException(400,'Hãy nhập nội dung hoặc thêm ảnh')
    for url in data.image_urls:
        if not url.startswith('/uploads/') or '/' in url[len('/uploads/'):]:raise HTTPException(400,'Đường dẫn ảnh không hợp lệ')
        if not (UPLOAD_DIR/url[len('/uploads/'):]).is_file():raise HTTPException(400,'Ảnh không tồn tại')
    p=SocialPost(user_id=u.id,caption=data.caption.strip(),location=data.location.strip())
    db.add(p);db.flush()
    for url in dict.fromkeys(data.image_urls):db.add(PostImage(post_id=p.id,url=url))
    db.commit();db.refresh(p)
    return post_out(p,db,u.id)

@app.get('/api/community/posts')
def community_feed(limit:int=Query(20,ge=1,le=50),before:int|None=None,location:str|None=None,
                   author_id:int|None=None,following_only:bool=False,guide_only:bool=False, authorization:str|None=Header(default=None),db:Session=Depends(get_db)):
    viewer_id=None
    if authorization and authorization.startswith('Bearer '):
        session=db.scalar(select(AuthSession).where(AuthSession.token_hash==hashlib.sha256(authorization[7:].encode()).hexdigest()))
        if session and session.expires_at.replace(tzinfo=timezone.utc)>datetime.now(timezone.utc):viewer_id=session.user_id
    stmt=select(SocialPost).order_by(SocialPost.id.desc()).limit(limit)
    if guide_only:stmt=stmt.join(User,SocialPost.user_id==User.id).where(User.role=='guide')
    if following_only:
        if not viewer_id:raise HTTPException(401,'Đăng nhập để xem người theo dõi')
        stmt=stmt.where(SocialPost.user_id.in_(select(Follow.following_id).where(Follow.follower_id==viewer_id)))
    if before:stmt=stmt.where(SocialPost.id<before)
    if location:stmt=stmt.where(SocialPost.location.ilike('%'+location[:100]+'%'))
    if author_id:stmt=stmt.where(SocialPost.user_id==author_id)
    return [post_out(p,db,viewer_id) for p in db.scalars(stmt).all()]

@app.delete('/api/community/posts/{post_id}')
def delete_post(post_id:int,u:User=Depends(auth_user),db:Session=Depends(get_db)):
    p=db.get(SocialPost,post_id)
    if not p:raise HTTPException(404,'Không tìm thấy bài viết')
    if p.user_id!=u.id:raise HTTPException(403,'Không thể xóa bài của người khác')
    for model in (PostLike,PostComment,PostImage):
        for obj in db.scalars(select(model).where(model.post_id==post_id)).all():db.delete(obj)
    db.delete(p);db.commit()
    return {'ok':True}

@app.post('/api/community/posts/{post_id}/like')
def toggle_like(post_id:int,u:User=Depends(auth_user),db:Session=Depends(get_db)):
    if not db.get(SocialPost,post_id):raise HTTPException(404,'Không tìm thấy bài viết')
    like=db.scalar(select(PostLike).where(PostLike.post_id==post_id,PostLike.user_id==u.id))
    if like:db.delete(like)
    else:db.add(PostLike(post_id=post_id,user_id=u.id))
    db.commit()
    return {'liked':not bool(like),'likes':db.scalar(select(func.count(PostLike.id)).where(PostLike.post_id==post_id))}

@app.get('/api/community/posts/{post_id}/comments')
def get_comments(post_id:int,db:Session=Depends(get_db)):
    if not db.get(SocialPost,post_id):raise HTTPException(404,'Không tìm thấy bài viết')
    return [{'id':c.id,'author':c.author.name,'user_id':c.user_id,'body':c.body,'created_at':c.created_at.isoformat()}
            for c in db.scalars(select(PostComment).where(PostComment.post_id==post_id).order_by(PostComment.id).limit(100)).all()]

@app.post('/api/community/posts/{post_id}/comments',status_code=201)
def add_comment(post_id:int,data:CommentIn,u:User=Depends(auth_user),db:Session=Depends(get_db)):
    if not db.get(SocialPost,post_id):raise HTTPException(404,'Không tìm thấy bài viết')
    c=PostComment(post_id=post_id,user_id=u.id,body=data.body.strip())
    if not c.body:raise HTTPException(400,'Bình luận không được để trống')
    db.add(c);db.commit();db.refresh(c)
    return {'id':c.id,'author':u.name,'body':c.body}

@app.post('/api/community/users/{user_id}/follow')
def follow_user(user_id:int,u:User=Depends(auth_user),db:Session=Depends(get_db)):
    if user_id==u.id:raise HTTPException(400,'Không thể tự theo dõi bản thân')
    if not db.get(User,user_id):raise HTTPException(404,'Không tìm thấy người dùng')
    f=db.scalar(select(Follow).where(Follow.follower_id==u.id,Follow.following_id==user_id))
    if f:db.delete(f)
    else:db.add(Follow(follower_id=u.id,following_id=user_id))
    db.commit()
    return {'following':not bool(f)}

@app.get('/api/community/users/{user_id}')
def community_profile(user_id:int,db:Session=Depends(get_db)):
    u=db.get(User,user_id)
    if not u:raise HTTPException(404,'Không tìm thấy người dùng')
    guide=db.scalar(select(Guide).where(Guide.user_id==user_id))
    return {'id':u.id,'name':u.name,'role':u.role,'guide_id':guide.id if guide else None,
            'posts':db.scalar(select(func.count(SocialPost.id)).where(SocialPost.user_id==user_id)),
            'followers':db.scalar(select(func.count(Follow.id)).where(Follow.following_id==user_id)),
            'following':db.scalar(select(func.count(Follow.id)).where(Follow.follower_id==user_id)),
            'bio':guide.bio if guide else '', 'city':guide.city if guide else '',
            'verified':guide.verified if guide else False,'rate_per_hour':guide.rate_per_hour if guide else None,
            'avatar_url':guide.avatar_url if guide else '', 'is_demo':guide.is_demo if guide else False}

@app.get('/api/guides/{guide_id}/public-reviews')
def public_guide_reviews(guide_id:int,db:Session=Depends(get_db)):
    if not db.get(Guide,guide_id):raise HTTPException(404,'Không tìm thấy hướng dẫn viên')
    rows=db.execute(select(Review).join(Booking,Review.booking_id==Booking.id).where(Booking.guide_id==guide_id,Booking.status=='completed').order_by(Review.id.desc()).limit(100)).scalars().all()
    values=[{'rating':r.rating,'comment':r.comment} for r in rows]
    return {'count':len(values),'average':sum(r['rating'] for r in values)/len(values) if values else 0,'reviews':values}

@app.get('/profile/{user_id}')
def profile_page(user_id:int):
    return FileResponse(ROOT/'static'/'profile.html')

@app.get('/api/community/users/{user_id}/relationship')
def relationship(user_id:int,u:User=Depends(auth_user),db:Session=Depends(get_db)):
    if not db.get(User,user_id):raise HTTPException(404,'Không tìm thấy người dùng')
    return {'following':bool(db.scalar(select(Follow.id).where(Follow.follower_id==u.id,Follow.following_id==user_id)))}


@app.get("/demo/profile")
def demo_profile_page():
    return FileResponse(ROOT / "static" / "demo_profile.html")
