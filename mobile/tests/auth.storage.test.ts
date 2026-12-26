import { afterEach, expect, it, vi } from "vitest";
import * as SecureStore from "expo-secure-store";
import { clearUserInfo, getUserInfo, setUserInfo, type User } from "../lib/_core/auth";

const platform = vi.hoisted(() => ({ OS: "web" }));
vi.mock("react-native", () => ({ Platform: platform }));
vi.mock("@/constants/oauth", () => ({ USER_INFO_KEY: "test-profile" }));
vi.mock("expo-secure-store", () => ({
  setItemAsync: vi.fn(),
  getItemAsync: vi.fn(),
  deleteItemAsync: vi.fn(),
}));

const user: User = {
  id: 1,
  openId: "fixture",
  name: null,
  email: null,
  loginMethod: null,
  lastSignedIn: new Date(0),
};

afterEach(() => {
  platform.OS = "web";
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  vi.clearAllMocks();
});

it("only removes the legacy Web profile, never reading or storing it", async () => {
  const localStorage = { getItem: vi.fn(), setItem: vi.fn(), removeItem: vi.fn() };
  vi.stubGlobal("window", { localStorage });
  await setUserInfo(user);
  expect(localStorage.removeItem).toHaveBeenCalledWith("test-profile");
  expect(await getUserInfo()).toBeNull();
  expect(localStorage.getItem).not.toHaveBeenCalled();
  expect(localStorage.setItem).not.toHaveBeenCalled();
  expect(SecureStore.setItemAsync).not.toHaveBeenCalled();
});

it("keeps Web auth usable when the browser blocks storage access", async () => {
  vi.stubGlobal("window", {
    get localStorage() {
      throw new Error("Storage disabled");
    },
  });
  vi.spyOn(console, "error").mockImplementation(() => {});
  await expect(clearUserInfo()).resolves.toBeUndefined();
  await expect(setUserInfo(user)).resolves.toBeUndefined();
  expect(await getUserInfo()).toBeNull();
});

it.each(["ios", "android"])("keeps the profile in SecureStore on %s", async (os) => {
  platform.OS = os;
  const stored = JSON.stringify(user);
  vi.mocked(SecureStore.getItemAsync).mockResolvedValueOnce(stored);
  await setUserInfo(user);
  expect(SecureStore.setItemAsync).toHaveBeenCalledWith("test-profile", stored);
  expect(await getUserInfo()).toEqual(JSON.parse(stored));
  expect(SecureStore.getItemAsync).toHaveBeenCalledWith("test-profile");
  await clearUserInfo();
  expect(SecureStore.deleteItemAsync).toHaveBeenCalledWith("test-profile");
});
