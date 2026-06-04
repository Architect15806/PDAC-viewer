from utils.qt_tools.color_mapper import AdaptiveColorMapper

color_mapper = AdaptiveColorMapper()

for label_id in range(1, 2000):
     color_mapper[label_id]