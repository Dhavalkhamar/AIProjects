/**
 * Shrink a meal photo in the browser before uploading it.
 *
 * The user picks the full-size photo (often 3-8 MB, 4000 x 3000 px). This
 * turns it into a ~1,024 px JPEG (typically 100-250 KB) on the device, so the
 * upload is many times smaller and Claude has fewer pixels to read.
 *
 *   const { blob, before, after } = await shrinkImage(file);
 *   form.append("image", blob, "meal.jpg");
 *
 * - Keeps the aspect ratio; only the long edge is limited.
 * - Applies the phone's rotation (EXIF orientation) so the photo is upright.
 * - Re-encoding drops all metadata, including GPS location, which is good
 *   for privacy.
 * - Never makes things worse: if the photo is already small, or the browser
 *   can't decode it (for example HEIC in Chrome), the original file is
 *   returned and the server's own resize handles it.
 */
export async function shrinkImage(file, { maxEdge = 1024, quality = 0.8 } = {}) {
  const before = file.size;
  let bitmap;
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch (_) {
    return { blob: file, before, after: before, width: null, height: null, shrunk: false };
  }

  const scale = Math.min(1, maxEdge / Math.max(bitmap.width, bitmap.height));
  const width = Math.round(bitmap.width * scale);
  const height = Math.round(bitmap.height * scale);

  // Already small enough and already JPEG: upload as is.
  if (scale === 1 && file.type === "image/jpeg" && before < 400 * 1024) {
    bitmap.close?.();
    return { blob: file, before, after: before, width, height, shrunk: false };
  }

  const canvas = typeof OffscreenCanvas !== "undefined"
    ? new OffscreenCanvas(width, height)
    : Object.assign(document.createElement("canvas"), { width, height });
  const ctx = canvas.getContext("2d");
  ctx.imageSmoothingQuality = "high";
  ctx.fillStyle = "#fff"; // transparent PNGs would otherwise turn black in JPEG
  ctx.fillRect(0, 0, width, height);
  ctx.drawImage(bitmap, 0, 0, width, height);
  bitmap.close?.();

  const blob = canvas.convertToBlob
    ? await canvas.convertToBlob({ type: "image/jpeg", quality })
    : await new Promise((res) => canvas.toBlob(res, "image/jpeg", quality));

  if (!blob || blob.size >= before) {
    return { blob: file, before, after: before, width, height, shrunk: false };
  }
  return { blob, before, after: blob.size, width, height, shrunk: true };
}
