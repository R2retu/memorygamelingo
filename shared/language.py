"""Topic and language data for Memory Game Lingo.

The whole app UI is in English. The player picks a topic (Animals,
Fruits, Vehicles, Nature, Food, Home), a language to learn and a difficulty on page 1.
The topic and language only change the figures on the board and the
words shown and spoken when a card is flipped.

Asset layout (paths relative to assets/):
- Animals (original topic): imagesp/<key>.jpg,
  audio/<key>.mp3 (English originals), audio/es/<key>.mp3,
  audio/fr/<key>.mp3.
- Fruits / Vehicles / Nature / Food / Home (added 2026-12-08): imagesp/<topic>/<key>.jpg,
  audio/<topic>/<key>.mp3 (English), audio/es/<topic>/<key>.mp3,
  audio/fr/<topic>/<key>.mp3.
"""

# (code, label shown in the home selector)
LANGUAGES = [
    ("en", "English"),
    ("fr", "French"),
    ("es", "Spanish"),
]

# topic key -> {"label": home pill label, "items": {item key: names}}
# Item order is the board order before shuffling.
TOPICS = {
    "animals": {
        "label": "Animals",
        "items": {
            "cat": {"en": "Cat", "fr": "Chat", "es": "Gato"},
            "dolphin": {"en": "Dolphin", "fr": "Dauphin", "es": "Delfín"},
            "duck": {"en": "Duck", "fr": "Canard", "es": "Pato"},
            "eagle": {"en": "Eagle", "fr": "Aigle", "es": "Águila"},
            "hummingbird": {"en": "Hummingbird", "fr": "Colibri", "es": "Colibrí"},
            "leopard": {"en": "Leopard", "fr": "Léopard", "es": "Leopardo"},
            "panda": {"en": "Panda", "fr": "Panda", "es": "Panda"},
            "parrot": {"en": "Parrot", "fr": "Perroquet", "es": "Loro"},
            "rabbit": {"en": "Rabbit", "fr": "Lapin", "es": "Conejo"},
            "turtles": {"en": "Turtles", "fr": "Tortues", "es": "Tortugas"},
        },
    },
    "fruits": {
        "label": "Fruits",
        "items": {
            "apple": {"en": "Apple", "fr": "Pomme", "es": "Manzana"},
            "banana": {"en": "Banana", "fr": "Banane", "es": "Banano"},
            "orange": {"en": "Orange", "fr": "Orange", "es": "Naranja"},
            "grapes": {"en": "Grapes", "fr": "Raisin", "es": "Uvas"},
            "strawberry": {"en": "Strawberry", "fr": "Fraise", "es": "Fresa"},
            "pineapple": {"en": "Pineapple", "fr": "Ananas", "es": "Piña"},
            "watermelon": {"en": "Watermelon", "fr": "Pastèque", "es": "Sandía"},
            "lemon": {"en": "Lemon", "fr": "Citron", "es": "Limón"},
            "pear": {"en": "Pear", "fr": "Poire", "es": "Pera"},
            "mango": {"en": "Mango", "fr": "Mangue", "es": "Mango"},
        },
    },
    "vehicles": {
        "label": "Vehicles",
        "items": {
            "car": {"en": "Car", "fr": "Voiture", "es": "Carro"},
            "bus": {"en": "Bus", "fr": "Bus", "es": "Autobús"},
            "train": {"en": "Train", "fr": "Train", "es": "Tren"},
            "airplane": {"en": "Airplane", "fr": "Avion", "es": "Avión"},
            "boat": {"en": "Boat", "fr": "Bateau", "es": "Barco"},
            "bicycle": {"en": "Bicycle", "fr": "Vélo", "es": "Bicicleta"},
            "motorcycle": {"en": "Motorcycle", "fr": "Moto", "es": "Moto"},
            "truck": {"en": "Truck", "fr": "Camion", "es": "Camión"},
            "helicopter": {"en": "Helicopter", "fr": "Hélicoptère", "es": "Helicóptero"},
            "rocket": {"en": "Rocket", "fr": "Fusée", "es": "Cohete"},
        },
    },
    "nature": {
        "label": "Nature",
        "items": {
            "beach": {"en": "Beach", "fr": "Plage", "es": "Playa"},
            "river": {"en": "River", "fr": "Rivière", "es": "Río"},
            "mountain": {"en": "Mountain", "fr": "Montagne", "es": "Montaña"},
            "forest": {"en": "Forest", "fr": "Forêt", "es": "Bosque"},
            "flower": {"en": "Flower", "fr": "Fleur", "es": "Flor"},
            "sun": {"en": "Sun", "fr": "Soleil", "es": "Sol"},
            "moon": {"en": "Moon", "fr": "Lune", "es": "Luna"},
            "rain": {"en": "Rain", "fr": "Pluie", "es": "Lluvia"},
            "snow": {"en": "Snow", "fr": "Neige", "es": "Nieve"},
            "tree": {"en": "Tree", "fr": "Arbre", "es": "Árbol"},
        },
    },
    "food": {
        "label": "Food",
        "items": {
            "bread": {"en": "Bread", "fr": "Pain", "es": "Pan"},
            "cheese": {"en": "Cheese", "fr": "Fromage", "es": "Queso"},
            "egg": {"en": "Egg", "fr": "Œuf", "es": "Huevo"},
            "cake": {"en": "Cake", "fr": "Gâteau", "es": "Pastel"},
            "pizza": {"en": "Pizza", "fr": "Pizza", "es": "Pizza"},
            "soup": {"en": "Soup", "fr": "Soupe", "es": "Sopa"},
            "rice": {"en": "Rice", "fr": "Riz", "es": "Arroz"},
            "salad": {"en": "Salad", "fr": "Salade", "es": "Ensalada"},
            "chicken": {"en": "Chicken", "fr": "Poulet", "es": "Pollo"},
            "fish": {"en": "Fish", "fr": "Poisson", "es": "Pescado"},
        },
    },
    "home": {
        "label": "Home",
        "items": {
            "house": {"en": "House", "fr": "Maison", "es": "Casa"},
            "door": {"en": "Door", "fr": "Porte", "es": "Puerta"},
            "window": {"en": "Window", "fr": "Fenêtre", "es": "Ventana"},
            "table": {"en": "Table", "fr": "Table", "es": "Mesa"},
            "chair": {"en": "Chair", "fr": "Chaise", "es": "Silla"},
            "bed": {"en": "Bed", "fr": "Lit", "es": "Cama"},
            "kitchen": {"en": "Kitchen", "fr": "Cuisine", "es": "Cocina"},
            "garden": {"en": "Garden", "fr": "Jardin", "es": "Jardín"},
            "lamp": {"en": "Lamp", "fr": "Lampe", "es": "Lámpara"},
            "key": {"en": "Key", "fr": "Clé", "es": "Llave"},
        },
    },
}

# Backwards-compatible alias (animals were the only topic before
# 2026-12-08).
ANIMAL_NAMES = TOPICS["animals"]["items"]


def item_name(topic: str, key: str, language: str) -> str:
    """Item name in the chosen language (falls back to English)."""
    names = TOPICS.get(topic, {}).get("items", {}).get(key, {})
    return names.get(language) or names.get("en") or key.capitalize()


def animal_name(key: str, language: str) -> str:
    return item_name("animals", key, language)


def image_path_for(topic: str, key: str) -> str:
    """Figure asset path (relative to assets/) for a topic item."""
    if topic == "animals":
        return f"imagesp/{key}.jpg"
    return f"imagesp/{topic}/{key}.jpg"


def audio_path_for(key: str, language: str, topic: str = "animals") -> str:
    """Audio asset path (relative to assets/) for an item in a language."""
    if topic == "animals":
        if language in ("es", "fr"):
            return f"audio/{language}/{key}.mp3"
        return f"audio/{key}.mp3"
    if language in ("es", "fr"):
        return f"audio/{language}/{topic}/{key}.mp3"
    return f"audio/{topic}/{key}.mp3"


# Exact durations (seconds, measured with ffprobe) of every spoken clip.
# The game uses them so one sound finishes before the next one starts
# (Robokob waits for the first card's sound before flipping the second).
AUDIO_DURATIONS = {
    "audio/cat.mp3": 1.45,
    "audio/dolphin.mp3": 1.55,
    "audio/duck.mp3": 1.70,
    "audio/eagle.mp3": 1.48,
    "audio/hummingbird.mp3": 1.88,
    "audio/leopard.mp3": 1.48,
    "audio/panda.mp3": 1.68,
    "audio/parrot.mp3": 1.65,
    "audio/rabbit.mp3": 1.44,
    "audio/turtles.mp3": 1.63,
    "audio/es/cat.mp3": 1.51,
    "audio/es/dolphin.mp3": 1.63,
    "audio/es/duck.mp3": 1.54,
    "audio/es/eagle.mp3": 1.58,
    "audio/es/hummingbird.mp3": 1.61,
    "audio/es/leopard.mp3": 1.73,
    "audio/es/panda.mp3": 1.56,
    "audio/es/parrot.mp3": 1.44,
    "audio/es/rabbit.mp3": 1.66,
    "audio/es/turtles.mp3": 1.90,
    "audio/fr/cat.mp3": 1.03,
    "audio/fr/dolphin.mp3": 1.18,
    "audio/fr/duck.mp3": 1.32,
    "audio/fr/eagle.mp3": 1.01,
    "audio/fr/hummingbird.mp3": 1.37,
    "audio/fr/leopard.mp3": 1.46,
    "audio/fr/panda.mp3": 1.15,
    "audio/fr/parrot.mp3": 1.32,
    "audio/fr/rabbit.mp3": 1.13,
    "audio/fr/turtles.mp3": 1.44,
    "audio/fruits/apple.mp3": 1.42,
    "audio/es/fruits/apple.mp3": 1.68,
    "audio/fr/fruits/apple.mp3": 1.13,
    "audio/fruits/banana.mp3": 1.49,
    "audio/es/fruits/banana.mp3": 1.63,
    "audio/fr/fruits/banana.mp3": 1.25,
    "audio/fruits/orange.mp3": 1.58,
    "audio/es/fruits/orange.mp3": 1.66,
    "audio/fr/fruits/orange.mp3": 1.15,
    "audio/fruits/grapes.mp3": 1.58,
    "audio/es/fruits/grapes.mp3": 1.70,
    "audio/fr/fruits/grapes.mp3": 1.18,
    "audio/fruits/strawberry.mp3": 1.73,
    "audio/es/fruits/strawberry.mp3": 1.58,
    "audio/fr/fruits/strawberry.mp3": 1.20,
    "audio/fruits/pineapple.mp3": 1.70,
    "audio/es/fruits/pineapple.mp3": 1.54,
    "audio/fr/fruits/pineapple.mp3": 1.37,
    "audio/fruits/watermelon.mp3": 1.78,
    "audio/es/fruits/watermelon.mp3": 1.66,
    "audio/fr/fruits/watermelon.mp3": 1.42,
    "audio/fruits/lemon.mp3": 1.44,
    "audio/es/fruits/lemon.mp3": 1.54,
    "audio/fr/fruits/lemon.mp3": 1.22,
    "audio/fruits/pear.mp3": 1.42,
    "audio/es/fruits/pear.mp3": 1.46,
    "audio/fr/fruits/pear.mp3": 1.25,
    "audio/fruits/mango.mp3": 1.54,
    "audio/es/fruits/mango.mp3": 1.56,
    "audio/fr/fruits/mango.mp3": 1.15,
    "audio/vehicles/car.mp3": 1.42,
    "audio/es/vehicles/car.mp3": 1.56,
    "audio/fr/vehicles/car.mp3": 1.32,
    "audio/vehicles/bus.mp3": 1.54,
    "audio/es/vehicles/bus.mp3": 1.75,
    "audio/fr/vehicles/bus.mp3": 1.13,
    "audio/vehicles/train.mp3": 1.49,
    "audio/es/vehicles/train.mp3": 1.49,
    "audio/fr/vehicles/train.mp3": 1.03,
    "audio/vehicles/airplane.mp3": 1.61,
    "audio/es/vehicles/airplane.mp3": 1.54,
    "audio/fr/vehicles/airplane.mp3": 1.06,
    "audio/vehicles/boat.mp3": 1.32,
    "audio/es/vehicles/boat.mp3": 1.56,
    "audio/fr/vehicles/boat.mp3": 1.15,
    "audio/vehicles/bicycle.mp3": 1.63,
    "audio/es/vehicles/bicycle.mp3": 1.80,
    "audio/fr/vehicles/bicycle.mp3": 1.10,
    "audio/vehicles/motorcycle.mp3": 1.80,
    "audio/es/vehicles/motorcycle.mp3": 1.49,
    "audio/fr/vehicles/motorcycle.mp3": 1.15,
    "audio/vehicles/truck.mp3": 1.39,
    "audio/es/vehicles/truck.mp3": 1.61,
    "audio/fr/vehicles/truck.mp3": 1.18,
    "audio/vehicles/helicopter.mp3": 1.87,
    "audio/es/vehicles/helicopter.mp3": 1.85,
    "audio/fr/vehicles/helicopter.mp3": 1.56,
    "audio/vehicles/rocket.mp3": 1.46,
    "audio/es/vehicles/rocket.mp3": 1.61,
    "audio/fr/vehicles/rocket.mp3": 1.20,
    "audio/nature/beach.mp3": 1.51,
    "audio/es/nature/beach.mp3": 1.56,
    "audio/fr/nature/beach.mp3": 1.22,
    "audio/nature/river.mp3": 1.49,
    "audio/es/nature/river.mp3": 1.51,
    "audio/fr/nature/river.mp3": 1.37,
    "audio/nature/mountain.mp3": 1.51,
    "audio/es/nature/mountain.mp3": 1.68,
    "audio/fr/nature/mountain.mp3": 1.32,
    "audio/nature/forest.mp3": 1.58,
    "audio/es/nature/forest.mp3": 1.56,
    "audio/fr/nature/forest.mp3": 1.18,
    "audio/nature/flower.mp3": 1.58,
    "audio/es/nature/flower.mp3": 1.46,
    "audio/fr/nature/flower.mp3": 1.25,
    "audio/nature/sun.mp3": 1.42,
    "audio/es/nature/sun.mp3": 1.46,
    "audio/fr/nature/sun.mp3": 1.27,
    "audio/nature/moon.mp3": 1.42,
    "audio/es/nature/moon.mp3": 1.46,
    "audio/fr/nature/moon.mp3": 1.10,
    "audio/nature/rain.mp3": 1.42,
    "audio/es/nature/rain.mp3": 1.54,
    "audio/fr/nature/rain.mp3": 1.08,
    "audio/nature/snow.mp3": 1.46,
    "audio/es/nature/snow.mp3": 1.46,
    "audio/fr/nature/snow.mp3": 1.15,
    "audio/nature/tree.mp3": 1.39,
    "audio/es/nature/tree.mp3": 1.54,
    "audio/fr/nature/tree.mp3": 1.10,
    "audio/food/bread.mp3": 1.37,
    "audio/es/food/bread.mp3": 1.49,
    "audio/fr/food/bread.mp3": 1.01,
    "audio/food/cheese.mp3": 1.63,
    "audio/es/food/cheese.mp3": 1.56,
    "audio/fr/food/cheese.mp3": 1.30,
    "audio/food/egg.mp3": 1.32,
    "audio/es/food/egg.mp3": 1.51,
    "audio/fr/food/egg.mp3": 1.03,
    "audio/food/cake.mp3": 1.39,
    "audio/es/food/cake.mp3": 1.61,
    "audio/fr/food/cake.mp3": 1.18,
    "audio/food/pizza.mp3": 1.51,
    "audio/es/food/pizza.mp3": 1.58,
    "audio/fr/food/pizza.mp3": 1.20,
    "audio/food/soup.mp3": 1.42,
    "audio/es/food/soup.mp3": 1.54,
    "audio/fr/food/soup.mp3": 1.13,
    "audio/food/rice.mp3": 1.56,
    "audio/es/food/rice.mp3": 1.61,
    "audio/fr/food/rice.mp3": 0.96,
    "audio/food/salad.mp3": 1.51,
    "audio/es/food/salad.mp3": 1.68,
    "audio/fr/food/salad.mp3": 1.25,
    "audio/food/chicken.mp3": 1.49,
    "audio/es/food/chicken.mp3": 1.56,
    "audio/fr/food/chicken.mp3": 1.10,
    "audio/food/fish.mp3": 1.54,
    "audio/es/food/fish.mp3": 1.68,
    "audio/fr/food/fish.mp3": 1.20,
    "audio/home/house.mp3": 1.58,
    "audio/es/home/house.mp3": 1.54,
    "audio/fr/home/house.mp3": 1.15,
    "audio/home/door.mp3": 1.37,
    "audio/es/home/door.mp3": 1.58,
    "audio/fr/home/door.mp3": 1.20,
    "audio/home/window.mp3": 1.51,
    "audio/es/home/window.mp3": 1.63,
    "audio/fr/home/window.mp3": 1.30,
    "audio/home/table.mp3": 1.46,
    "audio/es/home/table.mp3": 1.51,
    "audio/fr/home/table.mp3": 1.15,
    "audio/home/chair.mp3": 1.44,
    "audio/es/home/chair.mp3": 1.56,
    "audio/fr/home/chair.mp3": 1.20,
    "audio/home/bed.mp3": 1.32,
    "audio/es/home/bed.mp3": 1.49,
    "audio/fr/home/bed.mp3": 0.94,
    "audio/home/kitchen.mp3": 1.49,
    "audio/es/home/kitchen.mp3": 1.63,
    "audio/fr/home/kitchen.mp3": 1.27,
    "audio/home/garden.mp3": 1.49,
    "audio/es/home/garden.mp3": 1.61,
    "audio/fr/home/garden.mp3": 1.20,
    "audio/home/lamp.mp3": 1.39,
    "audio/es/home/lamp.mp3": 1.61,
    "audio/fr/home/lamp.mp3": 1.10,
    "audio/home/key.mp3": 1.37,
    "audio/es/home/key.mp3": 1.49,
    "audio/fr/home/key.mp3": 1.06,
}


def audio_duration(src: str) -> float:
    """Duration in seconds of a spoken clip (2.0 s fallback if unknown)."""
    return AUDIO_DURATIONS.get(src, 2.0)
