"""Batched decoder for the reference model. Keys of padding positions stay masked."""
import torch
import torch.nn.functional as F


class Cache:
    def __init__(self,model):
        self.model=model
        self.offset=0
        self.kv=[]

    @torch.inference_mode()
    def forward(self,ids,lengths=None):
        b,t=ids.shape
        first = self.offset==0
        m=self.model
        end=self.offset+t
        if end>len(m.cos):
            raise ValueError('cache full')
        if first:
            if (lengths is None or lengths.shape!=(b,) or
                    int(lengths.min())<1 or int(lengths.max())>t):
                raise ValueError('invalid lengths')
            self.prefix=t
            self.lengths=lengths
            pos=torch.arange(len(m.cos),device=ids.device)
            self.valid=((pos<lengths[:,None]) | (pos>=t))[:,None,None,:]
            c,s=m.cos[:t],m.sin[:t]
        else:
            if lengths is not None or t!=1 or b!=len(self.lengths):
                raise ValueError('need one new token per row')
            pos=self.lengths+(self.offset-self.prefix)
            c,s=m.cos[pos][:,None,None,:],m.sin[pos][:,None,None,:]

        def rotate(x):
            a,z=x.chunk(2,-1)
            return torch.cat([a*c-z*s,z*c+a*s],-1).to(x.dtype)

        x=m.embed(ids)
        for i,layer in enumerate(m.layers):
            q,k,v=layer.qkv(layer.attn_norm(x)).view(b,t,3,layer.heads,-1).permute(2,0,3,1,4)
            k=rotate(k)
            if first:
                shape=(b,layer.heads,len(m.cos),k.size(-1))
                self.kv.append((k.new_empty(shape),v.new_empty(shape)))
            keys,values=self.kv[i]
            keys[:,:,self.offset:end]=k
            values[:,:,self.offset:end]=v
            y=F.scaled_dot_product_attention(rotate(q),keys[:,:,:end],values[:,:,:end],
                                             attn_mask=None if first else self.valid[:,:,:,:end],
                                             is_causal=first,scale=layer.attention_scale)
            x=x+layer.proj(y.transpose(1,2).reshape_as(x))
            gate,up=layer.gate(layer.ff_norm(x)).chunk(2,-1)
            x=x+layer.down(F.silu(gate)*up)
        self.offset=end
        last=x[torch.arange(b,device=ids.device),lengths-1] if first else x[:,0]
        return m.readout(last)
