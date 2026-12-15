from bisect import bisect_left as b
import os
os.makedirs('/output',exist_ok=1)
for n in os.listdir('/input'):
 if n.endswith('.in'):
  d=[*map(int,open('/input/'+n).read().split())];i=1;o=[]
  for _ in range(d[0]):
   N=d[i];a=d[i+1:i+1+N];i+=N+1;t=[]
   for x in a:
    j=b(t,x);t[j:j+1]=[x]
   o.append(str(len(t)))
  open('/output/'+n[:-3]+'.out','w').write('\n'.join(o)+'\n')
