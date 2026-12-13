# Студийные фото Smartgesta — фоны и промпты владельца

Фоны по разделам — `media/studio/bg/<раздел>.webp`, какой раздел каким фоном и где «пол» — `media/studio/studio.json`
(`floor` — доля высоты кадра, где стоит объект; `alias` — разделы, которые берут чужой фон).

## Как используется сейчас (бесплатно)
`tools/media/media2.py` (workflow `media2.yml`): фото с Wikimedia Commons (автор и лицензия сохраняются) → вырезание объекта (rembg)
→ объект ставится на фон своего раздела с мягкой тенью и отражением. Сам объект не перерисовывается — детали остаются настоящими.

## Промпт 1 — вырезка (ИИ-генератор изображений)
```
Isolate the main object. Remove the background completely and cleanly. Keep only the vehicle/device and its natural shadows.
Ensure the edges are perfectly sharp and clean. Do not alter the object itself. Transparent background.
Negative: background, floor, sky, extra objects, messy edges, cut off parts, distorted shape
```

## Промпт 2 — постановка на студийный фон (Image 1 = фон раздела, Image 2 = объект)
```
Composite the object from Image 2 onto the studio background from Image 1. Remove the original background of the object perfectly and cleanly.
Place the object exactly in the center, resting naturally on the floor or pedestal.
CRITICAL: Match the studio lighting of the background. Add a realistic, soft contact shadow directly under the object and a subtle reflection if there is a glossy floor.
Keep the object facing slightly to the left (3/4 view).
Preserve the exact design, proportions, colors, and logos of the object. Do not invent or distort any details. Keep the object ultra-sharp, 8K, photorealistic.
Background must remain smooth and premium.
Negative: distorted object, extra parts, floating, harsh shadows, mismatched lighting, bright colors, text, logos, blur
```

## Правила (CLAUDE.md, правило 6)
- Картинка, сделанная ИИ-генератором, на сайте всегда с меткой «Иллюстрация» и идёт после настоящих фото.
- Исходник для генерации — фото с понятными правами (пресс-кит производителя, Wikimedia Commons с автором, своё фото).
  Перерисовка чужого фото нейросетью не снимает права автора исходника.
- Gemini API для картинок платный (бесплатной квоты нет): ~0,04–0,07 $ за картинку. Запуск — только после согласия владельца.
