clear all; clc;
t = linspace(0,0.2,500);
V = 230 * sin(2*pi*50*t+0);
V2 = 230 * sin(2*pi*50*t+pi/2);
V3 = 230 * sin(2*pi*100*t);
V4 = 230 * sin(2*pi*100*t+pi/2);

figure(1);

subplot(2, 2, 1);
plot(V, V);
title('1. V vs V');
xlabel('Napiecie (V)');
ylabel('Napiecie (V)');
axis equal;

subplot(2, 2, 2);
plot(V, V2);
title('2. V vs V (90)');
xlabel('Napiecie (V)');
ylabel('Napiecie (V)');
axis equal;

subplot(2, 2, 3);
plot(V, V3);
title('5. V vs V (100 Hz)');
xlabel('Napiecie (V)');
ylabel('Napiecie (V)');
axis equal;

subplot(2, 2, 4);
plot(V, V4);
title('8. V vs V (100 Hz, 90)');
xlabel('Napiecie (V)');
ylabel('Napiecie (V)');
axis equal;
