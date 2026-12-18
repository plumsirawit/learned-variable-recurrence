from site_guard import flags,patch,patch_safe

src = """module
lemma one : True := by trivial
lemma two :
    haveI : True := by trivial
    True := by trivial
lemma three : True := by trivial
"""
assert len(patch(src)[1])==3
assert flags(src,patch(src)[1])=={3:["haveI"]}
code,sites = patch_safe(src)
assert sites=={2:"one",6:"three"} and "trackCProbe 3" not in code
assert "haveI : True := by trivial" in code and code.count("trackCProbe")==2
other = src.replace("haveI : True := by trivial","haveI : True := by\n      trivial")
code,sites = patch_safe(other)
assert "haveI : True := by\n      trivial" in code and "trackCProbe 3" not in code
