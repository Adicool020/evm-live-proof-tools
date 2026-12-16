# Pure-python keccak-256 + ecrecover (personal_sign), no deps. Usage: ecrecover.py <msg> <sighex> <expected>
import sys
RC=[0x0000000000000001,0x0000000000008082,0x800000000000808a,0x8000000080008000,0x000000000000808b,0x0000000080000001,0x8000000080008081,0x8000000000008009,0x000000000000008a,0x0000000000000088,0x0000000080008009,0x000000008000000a,0x000000008000808b,0x800000000000008b,0x8000000000008089,0x8000000000008003,0x8000000000008002,0x8000000000000080,0x000000000000800a,0x800000008000000a,0x8000000080008081,0x8000000000008080,0x0000000080000001,0x8000000080008008]
R=[[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
M=(1<<64)-1
def rol(x,n): return ((x<<n)|(x>>(64-n)))&M if n else x
def keccak256(data):
 rate=136; s=[[0]*5 for _ in range(5)]
 padded=bytearray(data); padded.append(0x01)
 while len(padded)%rate!=rate-1: padded.append(0)
 padded.append(0x80)
 for off in range(0,len(padded),rate):
  blk=padded[off:off+rate]
  for i in range(rate//8):
   lane=int.from_bytes(blk[i*8:i*8+8],'little'); s[i%5][i//5]^=lane
  for rc in RC:
   C=[s[x][0]^s[x][1]^s[x][2]^s[x][3]^s[x][4] for x in range(5)]
   D=[C[(x-1)%5]^rol(C[(x+1)%5],1) for x in range(5)]
   for x in range(5):
    for y in range(5): s[x][y]^=D[x]
   B=[[0]*5 for _ in range(5)]
   for x in range(5):
    for y in range(5): B[y][(2*x+3*y)%5]=rol(s[x][y],R[x][y])
   for x in range(5):
    for y in range(5): s[x][y]=B[x][y]^((~B[(x+1)%5][y])&B[(x+2)%5][y])&M
   s[0][0]^=rc
 out=b''
 for i in range(4): out+=s[i%5][i//5].to_bytes(8,'little')
 return out
assert keccak256(b'').hex()=='c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470'
def recover(msg,sig):
 r=int.from_bytes(sig[:32],'big');sv=int.from_bytes(sig[32:64],'big');v=sig[64]-27
 h=keccak256(b'\x19Ethereum Signed Message:\n'+str(len(msg)).encode()+msg)
 P=2**256-2**32-977;N=0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
 y=pow((pow(r,3,P)+7)%P,(P+1)//4,P)
 if y%2!=v:y=P-y
 def add(A,B):
  if A is None:return B
  if B is None:return A
  x1,y1=A;x2,y2=B
  if x1==x2 and (y1+y2)%P==0:return None
  l=((3*x1*x1)*pow(2*y1,-1,P))%P if A==B else ((y2-y1)*pow(x2-x1,-1,P))%P
  x3=(l*l-x1-x2)%P;return x3,(l*(x1-x3)-y1)%P
 def mul(n,A):
  R=None
  while n:
   if n&1:R=add(R,A)
   A=add(A,A);n>>=1
  return R
 G=(0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)
 e=int.from_bytes(h,'big');Q=mul(pow(r,-1,N),add(mul(sv,(r,y)),mul(N-e%N,G)))
 return '0x'+keccak256(Q[0].to_bytes(32,'big')+Q[1].to_bytes(32,'big'))[-20:].hex()
if __name__=='__main__':
 msg=sys.argv[1].encode();sig=bytes.fromhex(sys.argv[2].removeprefix('0x'));exp=sys.argv[3]
 rec=recover(msg,sig);print('recovered',rec);print('expected ',exp);print('MATCH',rec.lower()==exp.lower())
