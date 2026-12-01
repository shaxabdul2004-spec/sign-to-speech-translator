import csv
import pickle
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from features import normalize

labels = []
samples = []
with open("data.csv") as file:
    for row in csv.reader(file):
        labels.append(row[0])
        samples.append(normalize(row[1:]))

X_train, X_test, y_train, y_test = train_test_split(
    samples, labels, test_size=0.2, stratify=labels, random_state=42
)

model = RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=42)
model.fit(X_train, y_train)

accuracy = model.score(X_test, y_test)
print(f"Accuracy on samples the model never saw: {accuracy:.0%}")

with open("model.pkl", "wb") as file:
    pickle.dump(model, file)
print("Model saved to model.pkl")
