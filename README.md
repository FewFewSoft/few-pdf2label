# few-pdf2label

A lightweight desktop utility for extracting shipping labels from PDF documents. PDF processing runs locally.

Supports exactly one label format: 4 × 6 inches. By design.

![PDF label extraction and preview](assets/screenshots/label-extraction.png)

<p align="center">
  Re-designed by Elfew.<br>
  Reworked by SuperMiaw.<br>
  Initially published by <a href="https://github.com/mershonc">Carson</a> as <a href="https://github.com/mershonc/Labelizer4x6">Labelizer4x6</a>.
</p>

## Getting started

Install [uv](https://docs.astral.sh/uv/), then run:

```console
git clone https://github.com/FewFewSoft/few-pdf2label.git
cd few-pdf2label
uv run --locked --no-dev few-pdf2label
```

Try the application with the [sample shipping label](samples/sample-shipping-label.pdf).

![Application at startup](assets/screenshots/startup.png)

## License

- Software: [GPLv3](LICENSE).
- Original FewFewSoft artwork: [CC BY 4.0](assets/references/LICENSE).
