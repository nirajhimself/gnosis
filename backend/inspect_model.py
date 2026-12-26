import pickle

with open("model.pkl", "rb") as f:
    model = pickle.load(f)

print("Model type:", type(model))
print("Model details:")
print(model)