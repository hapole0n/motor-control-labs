clear all; clc;
img_orig = imread("img/roblox.jpg");

figure(1)
image(img_orig)

figure(2)
img_zad1 = img_orig * 1.5;
image(img_zad1)

figure(3)
img_zad2 = img_orig * 0.5;
image(img_zad2)

figure(4)
img_zad3 = img_orig;
img_zad3(:,:,1) = img_orig(:,:,1) .* 0;
image(img_zad3)

figure(5)
img_zad4 = img_orig;
img_zad4(:,:,2) = img_orig(:,:,2) .* 0;
image(img_zad4)

figure(6)
img_zad5 = img_orig;
img_zad5(:,:,3) = img_orig(:,:,3) .* 0;
image(img_zad5)

figure(7)
img_zad6 = img_orig;
img_zad6(:,:,2) = img_orig(:,:,2) .* 0;
img_zad6(:,:,3) = img_orig(:,:,3) .* 0;
image(img_zad6)

figure(8)
img_zad7 = 255 - img_orig;
image(img_zad7)

figure(9)
img_zad8 = flipud(img_orig);
image(img_zad8)

figure(10)
img_zad9 = rot90(img_orig, -1);
image(img_zad9)
