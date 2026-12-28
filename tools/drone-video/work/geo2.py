import math,numpy as np
R=6378137.0; LA0,LO0=35.15,129.05; C=math.cos(math.radians(LA0))
def m(la,lo): return (np.radians(lo)*R, np.log(np.tan(np.pi/4+np.radians(la)/2))*R)
MX,MY=m(LA0,LO0); W=2*math.pi*R
def L(la,lo): a,b=m(la,lo); return (a-MX)*C,(b-MY)*C      # east, north (m)
def tile_origin(z,x,y): n=2**z; return ((x/n-.5)*W-MX)*C, ((.5-y/n)*W-MY)*C
def tsize(z): return W/2**z*C
def to_tile(e,n,z): return ((e/C+MX)/W+.5)*2**z, (.5-(n/C+MY)/W)*2**z
