import { API_BASE_URL } from "@/lib/api";
/**
 * SIMS GATE - Client Device Fingerprinting & Anti-Account Sharing Library
 * Stable browser installation identification and signed server-issued device token manager.
 * Note: Does not claim access to hardware MAC addresses (MAC addresses are not accessible to websites).
 */

const DEVICE_ID_KEY = "sims_gate_device_id";
const DEVICE_TOKEN_KEY = "sims_gate_device_token";

export interface DeviceMetadata {
  device_id: string;
  device_name: string;
  device_type: "desktop" | "mobile" | "tablet" | "other";
  operating_system: string;
  browser: string;
  screen?: string;
  timezone?: string;
  language?: string;
  hardware_concurrency?: number;
}

export interface DeviceRegistrationResult {
  success: boolean;
  status: "REGISTERED" | "VERIFIED" | "LIMIT_EXCEEDED" | "ACCOUNT_SUSPENDED" | "DEVICE_REVOKED" | "ADMIN_EXEMPT" | string;
  device_id?: string;
  device_name?: string;
  token?: string;
  active_devices_count?: number;
  max_allowed_devices?: number;
  message?: string;
  error?: string;
  registered_devices?: Array<{
    id: number;
    device_name: string;
    device_type: string;
    operating_system: string;
    browser: string;
    last_active_at: string;
    registered_at: string;
  }>;
}

/**
 * Returns or generates a stable UUID identifier for this browser installation.
 */
export function getOrCreateDeviceId(): string {
  if (typeof window === "undefined") {
    return "ssr-device-id";
  }

  let deviceId = localStorage.getItem(DEVICE_ID_KEY);
  if (!deviceId) {
    // Generate RFC4122 v4 UUID
    if (typeof crypto !== "undefined" && crypto.randomUUID) {
      deviceId = crypto.randomUUID();
    } else {
      deviceId = "dev-" + Date.now() + "-" + Math.random().toString(36).substring(2, 15);
    }
    localStorage.setItem(DEVICE_ID_KEY, deviceId);
  }
  return deviceId;
}

/**
 * Retrieves the stored signed server-issued device token.
 */
export function getStoredDeviceToken(): string {
  if (typeof window === "undefined") return "";
  return localStorage.getItem(DEVICE_TOKEN_KEY) || "";
}

/**
 * Stores the signed server-issued device token.
 */
export function storeDeviceToken(token: string): void {
  if (typeof window === "undefined" || !token) return;
  localStorage.setItem(DEVICE_TOKEN_KEY, token);
}

/**
 * Collects client browser characteristics & environment indicators.
 */
export function getClientDeviceMetadata(): DeviceMetadata {
  const device_id = getOrCreateDeviceId();

  if (typeof window === "undefined") {
    return {
      device_id,
      device_name: "Unknown Device",
      device_type: "desktop",
      operating_system: "Unknown OS",
      browser: "Unknown Browser",
    };
  }

  const ua = navigator.userAgent || "";
  const uaLower = ua.toLowerCase();

  // Detect Device Type
  let device_type: "desktop" | "mobile" | "tablet" | "other" = "desktop";
  if (/(ipad|tablet|(android(?!.*mobile))|(windows(?!.*phone)(.*touch))|kindle|playbook|silk|(puffin(?!.*(IP|AP|WP))))/.test(uaLower)) {
    device_type = "tablet";
  } else if (/(mobi|ipod|phone|blackberry|opera mini|fennec|minimo|symbian|psp|nintendo ds)/.test(uaLower)) {
    device_type = "mobile";
  }

  // Detect Operating System
  let operating_system = "Unknown OS";
  if (uaLower.includes("windows nt 10.0")) {
    operating_system = "Windows 11 / 10";
  } else if (uaLower.includes("windows")) {
    operating_system = "Windows PC";
  } else if (uaLower.includes("android")) {
    operating_system = "Android";
  } else if (uaLower.includes("iphone")) {
    operating_system = "iOS (iPhone)";
  } else if (uaLower.includes("ipad")) {
    operating_system = "iPadOS";
  } else if (uaLower.includes("mac os") || uaLower.includes("macintosh")) {
    operating_system = "macOS";
  } else if (uaLower.includes("linux")) {
    operating_system = "Linux";
  }

  // Detect Browser
  let browser = "Standard Browser";
  if (uaLower.includes("edg/")) {
    browser = "Microsoft Edge";
  } else if (uaLower.includes("chrome/") && !uaLower.includes("edg") && !uaLower.includes("opr")) {
    browser = "Google Chrome";
  } else if (uaLower.includes("firefox/")) {
    browser = "Mozilla Firefox";
  } else if (uaLower.includes("safari/") && !uaLower.includes("chrome")) {
    browser = "Apple Safari";
  } else if (uaLower.includes("opr/") || uaLower.includes("opera")) {
    browser = "Opera";
  }

  // Suggested Device Label
  const device_name = `${operating_system} (${browser})`;

  // Display metrics
  const screen = typeof window !== "undefined" ? `${window.screen.width}x${window.screen.height} (${window.devicePixelRatio || 1}dpr)` : "";
  const timezone = typeof Intl !== "undefined" ? Intl.DateTimeFormat().resolvedOptions().timeZone : "";
  const language = navigator.language || "en-US";
  const hardware_concurrency = navigator.hardwareConcurrency || 4;

  return {
    device_id,
    device_name,
    device_type,
    operating_system,
    browser,
    screen,
    timezone,
    language,
    hardware_concurrency,
  };
}

/**
 * Returns security request headers with device ID and token for backend APIs.
 */
export function getDeviceHeaders(): Record<string, string> {
  const device_id = getOrCreateDeviceId();
  const device_token = getStoredDeviceToken();
  const headers: Record<string, string> = {
    "X-Device-Id": device_id,
  };
  if (device_token) {
    headers["X-Device-Token"] = device_token;
  }
  return headers;
}

/**
 * Registers or verifies the current device with the Django backend.
 */
export async function registerOrVerifyCurrentDevice(
  userId?: number
): Promise<DeviceRegistrationResult> {
  const metadata = getClientDeviceMetadata();
  const token = getStoredDeviceToken();

  try {
    const res = await fetch(`${API_BASE_URL}/api/security/register-device/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...getDeviceHeaders(),
      },
      credentials: "include",
      body: JSON.stringify({
        ...metadata,
        device_token: token,
        user_id: userId,
      }),
    });

    const data: DeviceRegistrationResult = await res.json();

    if (res.ok && data.success) {
      if (data.token) {
        storeDeviceToken(data.token);
      }
    }

    return data;
  } catch (err) {
    console.warn("Failed to contact security verification service:", err);
    return {
      success: false,
      status: "NETWORK_ERROR",
      message: "Unable to connect to SIMS security verification server.",
    };
  }
}
