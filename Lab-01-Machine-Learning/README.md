#lab 1 - machine learning
# Lab 01: Sentiment Analysis Using Traditional Machine Learning

## Objective
To practise basic NLP tasks by building a sentiment classifier using text preprocessing, a Bag-of-Words (BOW) representation and a traditional machine learning model on the UCI Sentiment Labelled Sentences dataset.

## Tasks and Implementation
Notebook: [lab_01_machine_learning.ipynb](notebook/lab_01_machine_learning.ipynb)

1. **Load dataset:** Downloaded the UCI Sentiment Labelled Sentences dataset and combined the three source files (Amazon, IMDb, Yelp) into one DataFrame with `text` and `label` columns.
2. **Preprocessing:** Converted text to lowercase, removed punctuation and numbers using regex, removed extra whitespace, and created a `clean_text` column.
3. **Data exploration:** Displayed positive and negative examples, plotted the label distribution, and found the most frequent words (stopwords removed) in each class.
4. **Train/test split:** 80/20 split with `random_state=42` and stratification on the label.
5. **BOW representation:** Used `CountVectorizer`, fitted on the training set only.
6. **Model:** Trained a Logistic Regression classifier.
7. **Evaluation:** Calculated Accuracy, Precision, Recall and F1-score, and plotted a confusion matrix.
8. **New sentence test:** Built a `predict_sentiment()` function and tested it on unseen sentences.

## Results and Evidence

### Task 1: Dataset loaded
![Task 1](screenshots/task%201.png)

### Task 2: Original vs preprocessed text
![Task 2](screenshots/task%202.png)

### Task 3: Data exploration
![Task 3 - 1](screenshots/task%203_1.png)
![Task 3 - 2](screenshots/task%203_2.png)
![Task 3 - 3](screenshots/task%203_3.png)

### Task 4: Train/test split
![Task 4](screenshots/task%204.png)

### Task 5: BOW representation
![Task 5](screenshots/task%205.png)

### Task 6: Model training
![Task 6](screenshots/task%206.png)

### Task 7: Evaluation
![Task 7 - 1](screenshots/task%207_1.png)
![Task 7 - 2](screenshots/task%207_2.png)


### Task 8: Prediction on new sentences

"This movie was absolutely fantastic!" 
"The food was cold and the service was terrible." 

## Observations
- The dataset is balanced between positive and negative sentences, so accuracy is a reliable metric.
- Frequent words differ between classes: positive reviews contain words such as [XX], while negative reviews contain words such as [XX].
- The model achieved [XX]% accuracy and an F1-score of [XX]. [Say whether precision and recall were similar, and what the confusion matrix shows.]
- BOW ignores word order, so sentences with negation (e.g. "not good") can be misclassified.
- Challenges: [e.g. NameError because the earlier cell was not run, fixed by running all cells in order.]

## Learning Outcomes
- Applied basic text preprocessing (lowercasing, punctuation removal, whitespace cleaning).
- Learned how Bag-of-Words converts text into numerical features.
- Trained and evaluated a traditional ML classifier using Accuracy, Precision, Recall and F1.
- Understood the limitations of BOW compared with models that capture context.
