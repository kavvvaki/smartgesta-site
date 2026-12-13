# Smartgesta — инструкция по подготовке изображений и фоны

Этот документ должен храниться в репозитории рядом с `CLAUDE_HANDOFF_RU.md` и использоваться как постоянная спецификация для любого AI image workflow. Это пока промпты и инструкции, а не уже подключённый внешний image API.

## Важное ограничение исходных файлов
Во входном ZIP найдены 7 файлов `assets/bg/*.webp`, но это абстрактные фоновые текстуры, а не набор индивидуальных студийных backplates для фотосъёмки моделей. Отдельный архив владельца с индивидуальными фонами и фотографиями в этой загрузке отсутствует.

## Основной prompt A — isolate
```text
Isolate the main object. Remove the background completely and cleanly. Keep only the vehicle/device and its natural shadows. Ensure the edges are perfectly sharp and clean. Do not alter the object itself. Transparent background.
Negative: background, floor, sky, extra objects, messy edges, cut off parts, distorted shape.
```

## Основной prompt B — composite
```text
Composite the object from Image 2 onto the studio background from Image 1. Remove the original background of the object perfectly and cleanly. Place the object exactly in the center, resting naturally on the floor or pedestal.
CRITICAL: Match the studio lighting of the background. Add a realistic, soft contact shadow directly under the object and a subtle reflection if there is a glossy floor. Keep the object facing slightly to the left (3/4 view).
Preserve the exact design, proportions, colors, and logos of the object. Do not invent or distort any details. Keep the object ultra-sharp, 8K, photorealistic. Background must remain smooth and premium.
Negative: distorted object, extra parts, floating, harsh shadows, mismatched lighting, bright colors, text, logos, blur.
```

## Уточнённый вариант для точных моделей
```text
Create a faithful studio composite using Image 1 as the exact background plate and Image 2 as the exact source object. Preserve the source object's identity, dimensions, silhouette, materials, controls, ports, labels, manufacturer marks, model-specific design and color. Do not redesign, beautify, modernize, add, remove or hallucinate any component. Remove only the source background, keeping all real object edges and natural occlusion. Place the complete object on the studio floor/pedestal with correct perspective and a soft contact shadow matching Image 1. Use a clean 3/4 view only when that exact angle is present in Image 2; do not rotate or synthesize unseen sides. Keep the background unchanged. No generated words, captions, badges, decorative particles or watermark. Output one object only, sharp, photorealistic, high resolution.
Reject the result if model identity, logo, label, geometry or any product detail differs from Image 2.
```

## Правило про водяные знаки
Не удалять знаки фотографов, фотобанков, Wikimedia, издателей или правообладателей. Для своего Gemini-generated материала — использовать чистый исходный экспорт или заново выполнить генерацию в рамках условий инструмента; не подменять этим атрибуцию для чужой фотографии.

## Категорийные фоны
- Phones/tablets/watches: глубокий navy, вертикальная или слегка диагональная плоскость, холодный мягкий key light, без экранного текста.
- Laptops/PC/GPU/CPU: graphite/blue-black studio, аккуратный контурный свет, чистая поверхность, без летающих плат и лишних деталей.
- Photo/video: матовый anthracite, controlled cool key light, никаких вымышленных объективов/кнопок/надписей.
- Cars/motorcycles: charcoal studio cyclorama, широкая мягкая полоса света, реалистичная контактная тень; колёса не обрезать.
- Special machinery: industrial charcoal studio или чистый нейтральный выставочный павильон, верная геометрия стрелы/ковша/кабины/шин.
- Aircraft/ships: dark blue-grey hangar/horizon-neutral studio, без фантастического неба/воды, если объект исходно не снят в среде.
- Audio/home equipment: graphite studio, controlled softbox reflections, полный контур изделия.

## Требования к кадрам
Не создавать четыре файла из одного ракурса с кропом и поворотом. Минимальный набор — 3 разных подтверждённых ракурса; цель — 4. У модели меньше трёх реальных ракурсов — показывать меньше, без фальшивой карусели.

## Внутренние статусы
`pending_source` → `source_verified` → `isolated` → `composited` → `qa_passed` → `published`. Любой отклонённый файл остаётся в `rejected/` с причиной и не попадает в публичную медиабазу.
