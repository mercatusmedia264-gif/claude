import cv2,numpy as np,sys
A=sys.argv[1]; im=cv2.imread(A+'/photo-gym.jpg'); h,w=im.shape[:2]
m=np.full((h,w),cv2.GC_BGD,np.uint8)
P=lambda pts,v:cv2.fillPoly(m,[np.array(pts,np.int32)],v)
# zone probable (large) puis certaine (squelette)
P([(0,750),(110,735),(250,670),(345,625),(362,590),(360,500),(385,460),(430,452),(475,470),(490,520),(488,585),(530,592),(610,592),(760,580),(812,575),(870,600),(865,630),(800,635),(620,668),(590,745),(720,750),(860,720),(885,685),(925,695),(935,722),(1015,720),(1020,775),(930,778),(860,800),(640,858),(560,900),(530,1000),(540,1349),(410,1349),(400,920),(380,840),(340,830),(330,750),(240,755),(90,812),(0,805)],cv2.GC_PR_FGD)
for a,b,t in [((60,785),(120,770),12),((120,770),(290,705),22),((290,705),(400,660),40),((435,500),(435,610),70),((440,640),(470,860),110),((570,630),(720,610),20),((720,610),(800,600),12),((560,790),(880,745),45),((880,745),(990,745),20),((460,900),(480,1300),70)]: cv2.line(m,a,b,cv2.GC_FGD,t)
b=np.zeros((1,65));f=np.zeros((1,65)); cv2.grabCut(im,m,None,b,f,8,cv2.GC_INIT_WITH_MASK)
a=np.where((m==1)|(m==3),255,0).astype(np.uint8)
n,l,s,_=cv2.connectedComponentsWithStats(a); a=np.where(l==1+s[1:,4].argmax(),255,0).astype(np.uint8)
a=cv2.morphologyEx(a,cv2.MORPH_CLOSE,np.ones((5,5))); a=cv2.GaussianBlur(cv2.erode(a,np.ones((3,3))),(0,0),1.1)
cv2.imwrite(A+'/gymnaste-cut.png',np.dstack([im,a]))
