import csv
import pickle
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from features import normalize


def mirror(numbers):
    """The same hand flipped left-right (x becomes 1 - x), so the left hand works too."""
    flipped = [float(n) for n in numbers]
    flipped[0::3] = [1 - x for x in flipped[0::3]]
    return flipped


labels = []
hands = []
with open("data.csv") as file:
    for row in csv.reader(file):
        labels.append(row[0])
        hands.append(row[1:])

train_hands, test_hands, y_train, y_test = train_test_split(
    hands, labels, test_size=0.2, stratify=labels, random_state=42
)
# learn every hand as-is AND mirrored
X_train = [normalize(h) for h in train_hands] + [normalize(mirror(h)) for h in train_hands]
X_test = [normalize(h) for h in test_hands] + [normalize(mirror(h)) for h in test_hands]

model = RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=42)
model.fit(X_train, y_train + y_train)

accuracy = model.score(X_test, y_test + y_test)
print(f"Accuracy on samples the model never saw: {accuracy:.1%}")

with open("model.pkl", "wb") as file:
    pickle.dump(model, file)
print("Model saved to model.pkl")
