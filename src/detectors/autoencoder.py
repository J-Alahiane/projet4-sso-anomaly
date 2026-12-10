
import numpy as np
import keras
from keras import layers
from .base import Detector


def build_autoencoder(d, hidden=4, latent=2,
                      learning_rate=0.001):

    inputs = keras.Input(shape=(d,), name="input")

    # Encoder
    encoded = layers.Dense(
        hidden, activation="relu",
        name="encoder"
    )(inputs)

    # Latent space / Bottleneck
    bottleneck = layers.Dense(
        latent, activation="linear",
        name="latent"
    )(encoded)

    # Decoder
    decoded = layers.Dense(
        hidden, activation="relu",
        name="decoder"
    )(bottleneck)

    # Reconstruction
    outputs = layers.Dense(
        d, activation="linear",
        name="output"
    )(decoded)

    model = keras.Model(
        inputs, outputs, name="SSO_Autoencoder"
    )

    model.compile(
        optimizer=keras.optimizers.Adam(
            learning_rate=learning_rate
        ),
        loss="mse"
    )

    return model


class AutoencoderDetector(Detector):

    def __init__(self, name="autoencoder",
                 hidden=4, latent=2,
                 epochs=500, batch_size=32,
                 patience=20, seed=0,
                 learning_rate=0.001):

        self.name = name
        self.hidden = hidden
        self.latent = latent
        self.epochs = epochs
        self.batch_size = batch_size
        self.patience = patience
        self.seed = seed
        self.learning_rate = learning_rate

    def fit(self, X_train, X_val_legit=None):

        keras.utils.set_random_seed(self.seed)

        X_train = np.asarray(
            X_train, dtype=np.float32
        )

        self.model = build_autoencoder(
            d=X_train.shape[1],
            hidden=self.hidden,
            latent=self.latent,
            learning_rate=self.learning_rate
        )

        early_stopping = keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=self.patience,
            restore_best_weights=True
        )

        if X_val_legit is not None:
            X_val_legit = np.asarray(
                X_val_legit, dtype=np.float32
            )
            validation = (X_val_legit, X_val_legit)
        else:
            validation = None

        self.history = self.model.fit(
            X_train,
            X_train,
            validation_data=validation,
            validation_split=0.15 if validation is None else 0.0,
            epochs=self.epochs,
            batch_size=self.batch_size,
            callbacks=[early_stopping],
            verbose=0
        )

        return self

    def reconstruct(self, X):
        X = np.asarray(X, dtype=np.float32)
        return self.model.predict(X, verbose=0)

    def feature_errors(self, X):
        X = np.asarray(X, dtype=np.float32)
        X_hat = self.reconstruct(X)
        return np.square(X - X_hat)

    def score(self, X):
        return np.mean(self.feature_errors(X), axis=1)
