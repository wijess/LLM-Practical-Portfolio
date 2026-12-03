Self attention- Allows each token to look at the context of previous tokens.
Multi-head attention- Allows different heads to capture different patterns in the text.
Positional embeddings- Since attention does not understand word order, positional embeddings tell the model the position of each token.
Causal masking- Prevents the model from looking at future tokens during training, making next-token prediction work realistically.
Residual connections and Layer normalization- Help stabilise training in deep models and allow gradients to flow effectively.
Feed-forward layers- Process each token's representation further to learn more complex features.
AdamW optimizer- Helps reduce the loss efficiently during training.

