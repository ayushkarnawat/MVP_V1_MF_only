"""Export and dynamically quantize a local checker. Imports are lazy; nothing is downloaded."""
import argparse
import shutil
import sys
from pathlib import Path


def shrink(model_dir, out, *, transformers_module=None, torch_module=None, onnx_module=None, quantization_module=None):
    if transformers_module is None:
        import transformers as transformers_module
    if torch_module is None:
        import torch as torch_module
    if onnx_module is None:
        import onnx as onnx_module
    if quantization_module is None:
        from onnxruntime import quantization as quantization_module
    tokenizer = transformers_module.AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True)
    model = transformers_module.AutoModelForSequenceClassification.from_pretrained(str(model_dir), local_files_only=True).eval()
    inputs = tokenizer('Explain units', return_tensors='pt', truncation=True, max_length=128)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    original = Path(out).with_suffix('.fp32.onnx')
    torch_module.onnx.export(model, (inputs['input_ids'], inputs['attention_mask']), str(original),
        input_names=['input_ids', 'attention_mask'], output_names=['logits'], opset_version=17, dynamo=False,
        dynamic_axes={'input_ids': {0: 'batch', 1: 'sequence'}, 'attention_mask': {0: 'batch', 1: 'sequence'}, 'logits': {0: 'batch'}})
    onnx_module.checker.check_model(str(original))
    quantization_module.quantize_dynamic(str(original), str(out), weight_type=quantization_module.QuantType.QInt8,
        per_channel=True)
    onnx_module.checker.check_model(str(out))
    # The folder is what the server mounts: model.onnx, tokenizer.json and config.json (the names of the answers).
    tokenizer.save_pretrained(str(Path(out).parent))
    shutil.copyfile(Path(model_dir) / 'config.json', Path(out).parent / 'config.json')
    # Keep the full-size export for the before/after gate; shrinking itself never claims a pass.


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(argv)
    if not args.model.is_dir():
        raise ValueError('Local model directory required')
    shrink(args.model, args.out)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(type(error).__name__, file=sys.stderr)
        raise SystemExit('Checker export failed') from None
