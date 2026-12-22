# 26. Wind speed and humidity: operations, with the dew point over water

Status: accepted, 2026-12-22

Context: CMIP7 asks for `sfcWind`, `hurs` and `huss`. OpenIFS writes the wind's two components,
the temperature, the dew point and the surface pressure, and recipes have no square root or
exponential. The order matters too, because none of the three is linear: the table asks for the
mean of the speed, not the speed of the mean wind.

A dew point needs a convention below 0 °C: is the air saturated over water or over ice? The IFS
documentation (Cy48r1, part IV, section 3.9.2) says over water, as the WMO reports it. The files
agree: in January and July 1850 no dew point is above the temperature, and the relative humidity
over water reaches exactly 100 %. CMIP asks for `hurs` over water above 0 °C and over ice below.
So below 0 °C the vapour pressure comes from a formula over water, and the saturation it is
compared with from one over ice.

Decision: three recipe operations. `wind_speed(u, v)`; `relative_humidity(temperature, dewpoint)`,
where the air temperature alone chooses water or ice; and `specific_humidity(dewpoint, pressure)`.
The dew point is one over water at every temperature. The saturation formulas are Buck (1981) over
water and Alduchov and Eskridge (1996) over ice, with the constants the IFS documents (equation
7.5), so the vapour pressure is the one the model started from. Means are averaged after:
`time_mean(wind_speed(u, v))`.

Relative humidity is not cut at 100 %. Air saturated over water is above 100 % over ice (122 % at
-20 °C), and the model allows it: in January 1850, 28 % of the values below 0 °C are above 100 %.
The highest, 179 %, are in the coldest air. A cut would hide this and lower the means.

Consequences: AWI-ESM3's 18 outputs of the three variables come from the hourly means, which are
single model steps, and from snapshots. Reading the dew point as one over ice below 0 °C looks
right, as saturated air then gives 100 %, but it is too dry: in the January data by 5 points
between -10 and 0 °C, by 14 between -20 and -10 °C and by over 30 below -30 °C. A model whose dew
point is over ice needs another operation, which a plugin can register.
