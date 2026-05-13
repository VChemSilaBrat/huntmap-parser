from pyproj import Transformer

merc_x = 3803312.67
merc_y = 7464255.76

t1 = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)
lon1, lat1 = t1.transform(merc_x, merc_y)
print("From 3857:", lon1, lat1)

t2 = Transformer.from_crs("EPSG:3395", "EPSG:4326", always_xy=True)
lon2, lat2 = t2.transform(merc_x, merc_y)
print("From 3395:", lon2, lat2)

