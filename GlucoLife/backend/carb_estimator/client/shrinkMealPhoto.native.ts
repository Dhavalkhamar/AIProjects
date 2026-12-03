/**
 * React Native (Expo) version: shrink a meal photo on the phone, then upload.
 *
 *   npx expo install expo-image-manipulator expo-image-picker
 *
 * Usage:
 *   const pick = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ["images"], quality: 1 });
 *   if (!pick.canceled) {
 *     const small = await shrinkMealPhoto(pick.assets[0]);
 *     const estimate = await uploadMealPhoto(small.uri, "https://api.example.com", note);
 *   }
 *
 * Test on real iPhone and Android photos (portrait and landscape) that the
 * result is upright. Expo's docs don't say whether EXIF rotation is applied,
 * and once the photo is re-encoded the server can no longer fix it.
 */
import { ImageManipulator, SaveFormat } from "expo-image-manipulator";

export type PickedPhoto = { uri: string; width: number; height: number; fileSize?: number };
export type ShrunkPhoto = { uri: string; width: number; height: number; shrunk: boolean };

const MAX_EDGE = 1024;
const QUALITY = 0.8;

export async function shrinkMealPhoto(photo: PickedPhoto): Promise<ShrunkPhoto> {
  const { uri, width, height } = photo;
  const longEdge = Math.max(width, height);

  // Already small: skip the work. (HEIC from iPhone still goes through
  // the converter below, since the server only accepts JPEG/PNG/WebP/GIF.)
  const isHeic = /\.hei[cf]$/i.test(uri);
  if (longEdge <= MAX_EDGE && !isHeic && (photo.fileSize ?? 0) < 400 * 1024) {
    return { uri, width, height, shrunk: false };
  }

  // Resize only the long edge; the other side is calculated to keep the ratio.
  const size = width >= height ? { width: Math.min(MAX_EDGE, width), height: null }
                               : { width: null, height: Math.min(MAX_EDGE, height) };

  const context = ImageManipulator.manipulate(uri);
  context.resize(size);
  const rendered = await context.renderAsync();
  const saved = await rendered.saveAsync({ format: SaveFormat.JPEG, compress: QUALITY });
  return { uri: saved.uri, width: saved.width, height: saved.height, shrunk: true };
}

/** Upload the shrunk photo to the carb estimator API (whole-result endpoint). */
export async function uploadMealPhoto(uri: string, apiBase: string, note?: string, token?: string) {
  const form = new FormData();
  // React Native's FormData accepts a file descriptor object for local files.
  form.append("image", { uri, name: "meal.jpg", type: "image/jpeg" } as any);
  if (note) form.append("note", note);

  const res = await fetch(`${apiBase}/v1/meals/estimate-carbs`, {
    method: "POST",
    body: form,
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
  });
  if (!res.ok) throw new Error(`Estimate failed (${res.status})`);
  return res.json();
}
