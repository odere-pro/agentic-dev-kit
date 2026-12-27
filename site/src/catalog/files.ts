import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { resolve } from 'node:path';

const root = resolve(process.cwd(), '..');
const at = (path: string) => resolve(root, path);

export const exists = (path: string): boolean => existsSync(at(path));
export const isFolder = (path: string): boolean => exists(path) && statSync(at(path)).isDirectory();
export const read = (path: string): string => readFileSync(at(path), 'utf8');
export const readJson = <T>(path: string): T => JSON.parse(read(path)) as T;

export const names = (path: string): string[] => (exists(path) ? readdirSync(at(path)).sort() : []);
