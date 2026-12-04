# Fatim Zahra — WP3: autoencoder

## Your role

Build a small autoencoder, train it on legitimate sessions only, and use its reconstruction error as the anomaly score. It is compared with the enriched Isolation Forest on the same features, so any gain comes from the algorithm.

## Deliverables

- src/detectors/autoencoder.py with the class AutoencoderDetector
- notebooks/03_autoencoder.ipynb: training curves, variants, seed stability
- Architecture diagram and a report section explaining the model

## How an autoencoder works

It is a neural network trained to **output its own input**. In the middle is a narrow layer, the bottleneck, so it cannot copy: it must summarize.

```
 input (9)    hidden (4)    latent (2)    hidden (4)    output (9)
   x      -->   ReLU     -->  linear   -->   ReLU    -->  linear   = x_hat
 \_________ encoder ________/\_____________ decoder ______________/
```

**One neuron** computes z = w1·x1 + w2·x2 + … + b, then applies an activation. ReLU keeps positive values and sets negative ones to 0. The output layer is linear because standardized values can be negative.

**Parameters** (weights plus biases):

| Layer | Calculation | Count |
|---|---|---|
| 9 to 4 | 9×4 + 4 | 40 |
| 4 to 2 | 4×2 + 2 | 10 |
| 2 to 4 | 2×4 + 4 | 12 |
| 4 to 9 | 4×9 + 9 | 45 |
| Total | | 107 |

## How it learns

1. **Forward pass:** compute x_hat from x.
2. **Loss:** mean squared error between x and x_hat.
3. **Backpropagation:** compute how each weight changes the loss.
4. **Optimizer (Adam):** move the weights to reduce the loss.
5. Repeat over mini-batches; one pass over the training data is an **epoch**.

**Early stopping** watches the loss on legitimate validation sessions, stops when it no longer improves and restores the best weights.

## How it detects

```
 E(x) = (1/d) * sum over features of (x_j - x_hat_j)^2
```

The network only saw normal behaviour. A session unlike it is rebuilt badly, so its error is high.

**Illustration.** A normal session is rebuilt almost exactly, so E is close to 0. A session has scaled deny_ratio 4.0 and new_resource_ratio 3.5 but is rebuilt as 0.8 and 0.7, with the other seven features almost exact. E is about (3.2² + 2.8²) / 9 = 2.01, which is large. The per-feature errors also explain the alert.

## Work steps

1. **Model** with the Keras functional API; take the input size from the data, never hard-code 9.
2. **Training** with Adam (0.001), MSE, up to 500 epochs, batch 32, early stopping with patience 20.
3. **Checks:** training and validation loss fall then flatten; a far point gets a much higher error; atypical sessions score higher than normal ones.
4. **Variants on validation:** latent 1, 2, 3; hidden 4, 6; batch 16, 32; learning rate 0.001, 0.0003; 5 seeds each.
5. **Explaining alerts:** plot per-feature error for the top 5 alerts.

## Common pitfalls

- Training on data containing attacks: the model learns to rebuild them.
- ReLU on the output layer: negative values become impossible.
- Unscaled data: large counts dominate the error.
- Declaring the deep model better after a single seed.

## Definition of done

- Follows the Detector interface; input size comes from the data.
- Loss curves saved; best weights restored.
- Variant table and seed stability documented.
- Runs through Amin's evaluation code next to the enriched Isolation Forest.

## Questions you may be asked

| Question | Short answer |
|---|---|
| Why a bottleneck? | Without it the network could copy every input, including unusual ones |
| Why train on normal only? | So that unusual sessions are the ones it fails to rebuild |
| Is a deep model automatically better? | No; with 9 features and little data it may not beat Isolation Forest |
