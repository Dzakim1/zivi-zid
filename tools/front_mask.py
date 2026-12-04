# Start screen: per animation frame, a mask of the puppet strings and the scissors (thin parts + small white
# pieces touching red), drawn over the BEFORE tape. Run from the project folder: python tools/front_mask.py
import cv2, numpy as np, sys
A=[cv2.imread(f'mural_atlas_{i}.jpg') for i in (1,2)]
def frame(f):
    a=A[f//64]; f%=64; r,c=f//8,f%8; return a[r*512:(r+1)*512, c*512:(c+1)*512]
K=np.array([53,53,53],np.float32)
def mask(img, R=9):
    d=np.linalg.norm(img.astype(np.float32)-K,axis=2)
    a=(d>24).astype(np.uint8)
    ker=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(R,R))
    big=cv2.dilate(cv2.morphologyEx(a,cv2.MORPH_OPEN,ker),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
    thin=a&(1-big)
    n,lab,st,_=cv2.connectedComponentsWithStats(thin,8)
    keep=np.zeros_like(thin)
    for i in range(1,n):
        x,y,w,h,ar=st[i]
        if ar>=50 and max(w,h)>=25: keep[lab==i]=1
    # scissors held by the red figure: small pure-white pieces touching red
    b=img.astype(np.int16); white=(b.min(axis=2)>232).astype(np.uint8)
    red=((b[:,:,2]-np.maximum(b[:,:,0],b[:,:,1]))>80).astype(np.uint8)
    redn=cv2.dilate(red,np.ones((7,7),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(white,8)
    for i in range(1,n):
        if 20<=st[i][4]<=900 and (redn[lab==i]).any(): keep[cv2.dilate((lab==i).astype(np.uint8),np.ones((5,5),np.uint8))>0]=1
    keep&=a
    # fill enclosed holes (scissor rings)
    ff=keep.copy()*255; m=np.zeros((514,514),np.uint8); cv2.floodFill(ff,m,(0,0),128)
    keep=np.maximum(keep,(ff==0).astype(np.uint8))
    keep=cv2.dilate(keep,np.ones((3,3),np.uint8))&a
    return keep
if __name__ == '__main__':
    for k in range(2):
        at = np.zeros((2048, 2048), np.uint8)
        for f in range(64):
            F = k * 64 + f
            if F > 120: break
            m = mask(frame(F)); m[:, :250] = 0                 # left half: the big figure, never in front
            m = cv2.dilate(m, np.ones((3, 3), np.uint8)) * 255
            at[f // 8 * 256:(f // 8 + 1) * 256, f % 8 * 256:(f % 8 + 1) * 256] = cv2.resize(m, (256, 256), interpolation=cv2.INTER_AREA)
        cv2.imwrite(f'front_atlas_{k + 1}.png', at, [cv2.IMWRITE_PNG_COMPRESSION, 9])
