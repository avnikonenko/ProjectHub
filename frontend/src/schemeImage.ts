export type SchemeImageFormat = 'png' | 'jpeg';

export async function downloadSchemeImage(svg: SVGSVGElement, filename: string, format: SchemeImageFormat) {
  const { width, height } = svg.viewBox.baseVal;
  if (!Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) {
    throw new Error('Invalid diagram dimensions.');
  }

  // Use the entire SVG at 2× resolution, while bounding browser canvas memory.
  const scale = Math.min(2, 8192 / Math.max(width, height), Math.sqrt(16_000_000 / (width * height)));
  const canvas = document.createElement('canvas');
  canvas.width = Math.max(1, Math.floor(width * scale));
  canvas.height = Math.max(1, Math.floor(height * scale));
  const context = canvas.getContext('2d');
  if (!context) throw new Error('Canvas is unavailable.');

  const copy = svg.cloneNode(true) as SVGSVGElement;
  copy.style.removeProperty('width');
  copy.style.removeProperty('height');
  copy.setAttribute('width', String(canvas.width));
  copy.setAttribute('height', String(canvas.height));
  const source = new XMLSerializer().serializeToString(copy);
  const imageUrl = URL.createObjectURL(new Blob([source], { type: 'image/svg+xml;charset=utf-8' }));
  try {
    const image = new Image();
    image.src = imageUrl;
    await image.decode();
    context.fillStyle = getComputedStyle(svg).getPropertyValue('--surface').trim() || '#fff';
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
  } finally {
    URL.revokeObjectURL(imageUrl);
  }

  const mimeType = `image/${format}`;
  const blob = await new Promise<Blob | null>(resolve => canvas.toBlob(resolve, mimeType, 0.94));
  if (!blob || blob.type !== mimeType) throw new Error('The image format is unavailable.');

  const downloadUrl = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = downloadUrl;
  link.download = `${filename}.${format}`;
  document.body.append(link);
  try {
    link.click();
  } finally {
    link.remove();
    // Let the browser consume the URL before releasing the file.
    setTimeout(() => URL.revokeObjectURL(downloadUrl), 1000);
  }
}
