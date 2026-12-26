syms t y(t)
dy = diff(y,t)
eq = dy + 2*y == 1
conn = [y(0)==0]
var = dsolve(eq, conn)
fplot(var, [0, 5])
