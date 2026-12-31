"""Train the checker using a pre-downloaded local Hing-RoBERTa directory."""
import argparse
import sys
from pathlib import Path

from rows import read_rows


def _optimizer(model):
    """The new last layer learns ten times faster than the model it sits on (accuracy test, 29 December 2026)."""
    import torch
    groups = {}
    for name, weights in model.named_parameters():
        groups.setdefault('classifier' in name, []).append(weights)
    return torch.optim.AdamW([{'params': weights, 'lr': 0.0003 if last else 0.00003} for last, weights in groups.items()],
                             weight_decay=0.01)


def train(rows, model_dir, out, seed, *, transformers_module=None, optimizer=_optimizer, graphics_card=None):
    if transformers_module is None:
        import transformers as transformers_module
    if graphics_card is None:
        import torch
        graphics_card = torch.cuda.is_available()
    tf = transformers_module
    tf.set_seed(seed)
    labels = sorted({row['skill'] for row in rows})
    if not labels:
        raise ValueError('Empty practice set')
    tokenizer = tf.AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True)
    model = tf.AutoModelForSequenceClassification.from_pretrained(str(model_dir), local_files_only=True,
        num_labels=len(labels), id2label=dict(enumerate(labels)), label2id={label: i for i, label in enumerate(labels)})
    data = [{**tokenizer(row['text'], truncation=True, max_length=128), 'labels': labels.index(row['skill'])} for row in rows]
    args = tf.TrainingArguments(output_dir=str(out), seed=seed, data_seed=seed, num_train_epochs=6,
        learning_rate=0.00003, warmup_ratio=0.1, label_smoothing_factor=0.05,
        per_device_train_batch_size=32, per_device_eval_batch_size=32,
        report_to=[], save_strategy='no', logging_strategy='epoch', disable_tqdm=True,
        use_cpu=not graphics_card, bf16=graphics_card)
    trainer = tf.Trainer(model=model, args=args, train_dataset=data, data_collator=tf.DataCollatorWithPadding(tokenizer),
                         optimizers=(optimizer(model), None))
    trainer.train()
    model.save_pretrained(str(out))
    tokenizer.save_pretrained(str(out))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--set', dest='dataset', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--model', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args(argv)
    model = args.model or args.dataset.parent / 'hing-roberta'
    out = args.out or args.dataset.parent / 'checker'
    if not model.is_dir():
        raise ValueError('Local model directory required')
    train(read_rows(args.dataset), model, out, args.seed)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # The kind of error only: its text could hold a question.
        print(type(error).__name__, file=sys.stderr)
        raise SystemExit('Checker training failed') from None
