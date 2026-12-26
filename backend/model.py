from sklearn.ensemble import RandomForestRegressor
import joblib

def train_model(X, y):
    model = RandomForestRegressor(n_estimators=100)
    model.fit(X, y)
    joblib.dump(model, "model.pkl")
    return model

def load_model():
    return joblib.load("model.pkl")
