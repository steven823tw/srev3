import { httpClient } from "./client";

// ─── Types ────────────────────────────────────────────────────

export type Role = "admin" | "operator" | "viewer";

export interface User {
  id: number;
  username: string;
  role: Role;
  email: string | null;
  is_active: boolean;
  last_login: string | null;
  created_at: string | null;
}

export interface UserCreateRequest {
  username: string;
  password: string;
  role?: Role;
  email?: string;
}

export interface UserUpdateRequest {
  username?: string;
  password?: string;
  role?: Role;
  email?: string;
  is_active?: boolean;
}

export interface Permission {
  id: number;
  role: string;
  resource: string;
  action: string;
}

export interface PermissionCreateRequest {
  role: string;
  resource: string;
  action: string;
}

export interface UserListResponse {
  items: User[];
  total: number;
}

export interface PermissionListResponse {
  items: Permission[];
  total: number;
}

// ─── Auth ─────────────────────────────────────────────────────

export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

/** Authenticate and get JWT token */
export async function login(data: LoginRequest): Promise<LoginResponse> {
  return httpClient.post("/rbac/login", data);
}

// ─── User CRUD ────────────────────────────────────────────────

/** Create a new user */
export async function createUser(data: UserCreateRequest): Promise<User> {
  return httpClient.post("/rbac/users", data);
}

/** List all users */
export async function getUsers(): Promise<UserListResponse> {
  return httpClient.get("/rbac/users");
}

/** Get a single user by ID */
export async function getUser(id: number): Promise<User> {
  return httpClient.get(`/rbac/users/${id}`);
}

/** Update a user (patch) */
export async function updateUser(id: number, data: UserUpdateRequest): Promise<User> {
  return httpClient.put(`/rbac/users/${id}`, data);
}

/** Deactivate a user (soft delete) */
export async function deleteUser(id: number): Promise<{ success: boolean }> {
  return httpClient.delete(`/rbac/users/${id}`);
}

// ─── Permissions ─────────────────────────────────────────────

/** List all permissions, optionally filtered by role */
export async function getPermissions(role?: string): Promise<PermissionListResponse> {
  const params = role ? { role } : {};
  return httpClient.get("/rbac/permissions", { params });
}

/** Add a new permission */
export async function addPermission(data: PermissionCreateRequest): Promise<Permission> {
  return httpClient.post("/rbac/permissions", data);
}

/** Seed the default RBAC permission matrix */
export async function seedPermissions(): Promise<{ success: boolean; permissions_added: number }> {
  return httpClient.post("/rbac/seed");
}
