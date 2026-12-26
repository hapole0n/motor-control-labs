clear all; clc;
figure(1)
t = linspace(0,0.5,500);
Vin1 = 230*sin(2*pi*50*t);
Iin1 = 230/5*sin(2*pi*50*t);

Vin2 = 230*sin(2*pi*50*t);
Iin2 = 230/(1/(2*pi*50e-6))*sin(2*pi*50*t-pi/2);

plot(t, Vin1, t, Vin2, t, Iin1, t, Iin2)
