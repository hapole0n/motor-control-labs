syms t y(t)
dy = diff(y, t)
dy2 = diff(dy, t)
eq = 2*dy2 + dy + 4*y == 1
conn = [y(0)==0, dy(0)==0]
var = dsolve(eq, conn)
fplot(var, [0,25])
