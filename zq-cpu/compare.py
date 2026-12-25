import ctypes as c,numpy as np,time,statistics as st,random
from pathlib import Path
import sys
b=Path(sys.argv[1]).resolve()
lib=c.CDLL(str(b/'libggml-cpu.so'))
lib.ggml_cpu_init()
rng=np.random.default_rng(19)
for blocks in [16,16384]:
 n=blocks*256
 x,y=[rng.standard_normal(n,dtype=np.float32) for _ in range(2)]
 def quant(name,v,size):
  buf=c.create_string_buffer(size*blocks)
  f=getattr(lib,'quantize_row_'+name+'_ref');f.restype=None;f(c.c_void_p(v.ctypes.data),buf,c.c_longlong(n))
  return buf
 a=quant('q8_K',y,292)
 funcs={}
 for name,size in [('q3_K',110),('q3_zq',114)]:
  q=quant(name,x,size);d=np.empty_like(x)
  getattr(lib,'dequantize_row_'+name)(q,c.c_void_p(d.ctypes.data),c.c_longlong(n))
  print(blocks,name,'weight_sqnr_db',10*np.log10((x@x)/((d-x)@(d-x))))
  for tag in (['','_generic']):
   f=getattr(lib,'ggml_vec_dot_'+name+'_q8_K'+tag)
   f.restype=None;v=c.c_float()
   args=(n,c.byref(v),c.c_size_t(),q,c.c_size_t(),a,c.c_size_t(),1)
   f(*args);print(name+tag,v.value)
   if not tag:val=v.value
   else: assert abs(v.value-val)<0.001+abs(val)*1e-4
   funcs[name+tag]=(f,args)
 order=list(funcs);times={k:[] for k in order};runs=max(6,20000000//n)
 for _ in range(9):
  random.Random(_).shuffle(order)
  for k in order:
   f,args=funcs[k];start=time.perf_counter_ns()
   for j in range(runs):f(*args)
   times[k].append(n*runs/(time.perf_counter_ns()-start))
 for k,a in times.items():print(blocks,k,'GW/s median min max',*[round(t,3) for t in (st.median(a),min(a),max(a))])
