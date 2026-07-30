const PRODUCT_NAMES: Record<string, string> = {
  PROD001: "Smartphone XYZ Pro",
  PROD002: "Laptop UltraBook 14",
  PROD003: "Wireless Noise-Canceling Headphones",
  PROD004: "Smartwatch Gen 5",
  PROD005: "Ceramic Coffee Mug Set",
  PROD006: "Orthopedic Pillow",
  PROD007: "Robot Vacuum Cleaner",
  PROD008: "Blender 1000W",
  PROD009: "Basic Cotton T-Shirt",
  PROD010: "Slim Fit Jeans",
  PROD011: "Running Shoes",
  PROD012: "Winter Jacket",
};

export function getProductName(productId: string): string {
  return PRODUCT_NAMES[productId] ?? productId;
}
