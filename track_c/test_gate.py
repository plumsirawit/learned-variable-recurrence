from gate import substitute,valid
from prefix import patch

text = "module\n\ntheorem foo (n : Nat) :\n    n = n := by\n  exact rfl\n\ntheorem bar : True := by trivial\n"
assert patch(text)[1]=={3:"foo",7:"bar"}
assert substitute(text,3,0)==text.split(":= by")[0]+":= by rfl\n"
assert substitute(text,7,2).endswith("bar : True := by grind\n")
err = ["error",1,2]
assert valid([dict(name="A.foo",line=3,gated=True,solved=None,actions=[err,err],count=[41,[1,2]])],{3:"foo"},True)
assert valid([dict(name="A.foo",line=3,gated=False,solved=0,actions=[["ok",1,2]],count=None)],{3:"foo"},False)
