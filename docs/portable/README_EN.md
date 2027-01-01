# DepthTricia 1.1

[Deutsch](README_DE.md)

Create a stereo pair from a photo using an estimated depth map.

## Requirements and startup

Extract the entire package into a writable folder. On Windows, run `DepthTricia.exe`.Use 64-bit Windows with a CPU or a supported NVIDIA GPU. For offline setup leave the matching runtime and model archives next to the extracted program folder.

## First steps

1. Select a single image or an image folder.
2. Use **Use a subfolder inside the input folder** or choose a custom output folder.
3. Select a preset. For CPU processing, choose **CPU**.
4. Adjust deviation and stereo-window position as needed.
5. Optionally select grayscale anaglyphs, **Output original size** or **Save depth map as PNG**.
6. Click **Start**.

The selected model, resolution, device and edge settings remain visible beside the preset list. **Cancel** requests cancellation; the current processing step may need to finish first.

## Controls

### Stereo controls

**Deviation** controls the horizontal depth range; the default is **15‰**. **Stereo-window position** distributes that depth relative to the picture plane; the default is **100%**.

The additional setback moves the entire scene behind the stereo window. Any gaps created at the image borders are filled automatically. It is available only at a window position of 100%.

**Floating-window curtains** mask edge areas. Near-point display and slider behaviour follow SplatTricia: ranges, steps, symmetry and mutual exclusions are retained. The near-point display describes the scene from deviation and stereo-window position, before the additional setback and curtains.

Automatic 2D-to-3D conversion remains an estimate. Check depth, window placement and image edges visually, especially for projection.

## Input and output

SBS images in `sbs/` and optional cross-view images in `cross/` support JPEG 90 or 95 (4:4:4), 8- or 16-bit PNG and TIFF, AVIF and WebP. Optional anaglyphs in `anaglyph/` support JPEG 90 or 95 and 16-bit PNG or TIFF.

Input is a still photo such as JPEG, PNG, TIFF, WebP or AVIF. Existing results with the same name can be replaced. Include settings in file names or use separate destinations for variations.

## Models and downloads

### Models and presets

Presets select the depth model, processing device, resolution and edge fix together.

| Preset | Model | Depth resolution | Processing |
| --- | --- | --- | --- |
| Standard | DA3 Mono Large | 1218 | Automatic |
| CPU | DA2 Small | Model default: 518 | CPU |
| Quick | DA2 Small | Model default: 518 | Automatic |
| Balanced | DA3 Mono Large | Model default: 504 | Automatic |
| Fine (experimental) | DA3 Mono Large | 2048 | Automatic |
| Depth Pro | Depth Pro | Native: 1536 × 1536 internally | Automatic |

All built-in presets use edge fix **2 horizontal / 1 vertical**. **Automatic** selects CUDA when available, otherwise CPU. Custom presets save model, device, resolution and edge fix together. Depth Anything accepts custom resolutions from 196 to 4096 and internally rounds up to its 14-pixel grid; 2048 becomes 2058. Depth Pro's internal resolution stays fixed.

Depth Pro uses iw3's preprocessing and native inverse-depth map, without first enlarging that map to the working image size. Output photos retain their selected size; small-source depth maps follow iw3's size handling. Previous Depth Pro caches are recalculated automatically. The original Apple model and weights are unchanged, as are model precision settings. **Fine** remains experimental: very high depth resolutions or deviation can produce incorrect learned hole masks. No resolution, deviation or device is reduced automatically.

DA3 at high resolution, Depth Pro and original-size inpainting need more time and memory. Settings and the selected device are never reduced automatically after a memory error.

## Settings and data

Personal settings are stored in `settings.json`. Depth estimation can reuse data in `_temp/`. Optional 16-bit PNG files in `depth_maps/` contain relative depth, with white indicating near objects. Changing the model or input requires a new estimate.

## Keyboard shortcuts

Use Tab and Shift+Tab to move between controls. Space toggles a focused checkbox.

## Troubleshooting

If output is missing, check the destination path and free space first. For processing errors see `logs/depthtricia_error.log`.

## Licenses and sources

The original program code and documentation use the [MIT license](LICENSE.txt). Third-party components and models retain their respective terms.

See `licenses/` for notices.

[Project page](https://github.com/muelli1975/DepthTricia)
