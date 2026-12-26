syms t y(t)
dy = diff(y,t)
dy2 = diff(dy,t)
dy3 = diff(dy2,t)
eq = 3*dy3 + 2*dy2 + dy + 4*y == 1
conn = [y(0)==0, dy(0)==0, dy2(0)==0]
var = dsolve(eq, conn)
fplot(var, [0, 25])
