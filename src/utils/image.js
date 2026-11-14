const ALLOWED_TYPES = ["image/jpeg", "image/jpg", "image/png", "image/webp", "image/bmp"];

function canvasToBlob(canvas, quality) {
  return new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", quality));
}

/**
 * 上传前压缩图片：最长边缩到 2000px，JPEG 重新编码，
 * 既能加快上传，也能把手机大图压到百度 OCR 的大小限制以内。
 */
export async function compressImage(
  file,
  { maxSize = 2000, maxBytes = 2.6 * 1024 * 1024 } = {},
) {
  if (!file?.type?.startsWith("image/")) {
    throw new Error("请选择一张图片文件。");
  }
  if (!ALLOWED_TYPES.includes(file.type.toLowerCase())) {
    throw new Error("只支持 JPG、PNG、WEBP、BMP 格式，请先转换图片格式。");
  }

  let bitmap;
  try {
    bitmap = await createImageBitmap(file);
  } catch {
    // 浏览器无法解码（例如部分 HEIC）时交给后端判断
    return file;
  }

  const scale = Math.min(1, maxSize / Math.max(bitmap.width, bitmap.height));
  const width = Math.max(1, Math.round(bitmap.width * scale));
  const height = Math.max(1, Math.round(bitmap.height * scale));

  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext("2d");
  if (!context) {
    bitmap.close?.();
    return file;
  }
  context.fillStyle = "#ffffff";
  context.fillRect(0, 0, width, height);
  context.drawImage(bitmap, 0, 0, width, height);
  bitmap.close?.();

  let quality = 0.9;
  let blob = await canvasToBlob(canvas, quality);
  while (blob && blob.size > maxBytes && quality > 0.55) {
    quality -= 0.1;
    blob = await canvasToBlob(canvas, quality);
  }

  if (!blob) return file;
  if (blob.size >= file.size && scale === 1) return file;

  const baseName = (file.name || "timetable").replace(/\.[^.]+$/, "");
  return new File([blob], `${baseName}.jpg`, { type: "image/jpeg" });
}
