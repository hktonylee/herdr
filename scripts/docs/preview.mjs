import { readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import {
  compareGitTree,
  createGit,
  extractGitTree,
  gitPathExists,
  resolveCommit,
} from './snapshot.mjs';

const scriptDir = dirname(fileURLToPath(import.meta.url));
const repoRoot = process.env.HERDR_DOCS_REPO_ROOT
  ? resolve(process.env.HERDR_DOCS_REPO_ROOT)
  : resolve(scriptDir, '../..');
const git = createGit(repoRoot);
const sourceRoot = 'docs/next/website';
const snapshotRoot = resolve(repoRoot, 'docs/preview/website');
const sourceCommitPath = resolve(repoRoot, 'docs/preview/source-commit');
const fullShaPattern = /^[0-9a-f]{40}$/;

export async function snapshotPreview(ref) {
  const commit = resolveCommit(git, ref);
  if (!gitPathExists(git, commit, `${sourceRoot}/src/content/docs`)) {
    throw new Error(`${commit} does not contain staged website documentation`);
  }
  if (!gitPathExists(git, commit, `${sourceRoot}/src/data/config-reference.json`)) {
    throw new Error(`${commit} does not contain the staged config reference`);
  }
  await extractGitTree(git, commit, sourceRoot, snapshotRoot);
  await writeFile(sourceCommitPath, commit + '\n');
  process.stdout.write(`snapshotted preview documentation from ${commit}\n`);
}

export async function checkPreview() {
  const commit = (await readFile(sourceCommitPath, 'utf8')).trim();
  if (!fullShaPattern.test(commit)) {
    throw new Error(`${sourceCommitPath} must contain a full preview commit SHA`);
  }
  if (!gitPathExists(git, commit, `${sourceRoot}/src/content/docs`)) {
    throw new Error(`${commit} does not contain staged website documentation`);
  }
  if (!gitPathExists(git, commit, `${sourceRoot}/src/data/config-reference.json`)) {
    throw new Error(`${commit} does not contain the staged config reference`);
  }
  await compareGitTree(git, commit, sourceRoot, snapshotRoot);
  process.stdout.write(`validated preview documentation snapshot ${commit}\n`);
}

async function main() {
  const [command, value] = process.argv.slice(2);
  if (command === 'snapshot' && value) {
    await snapshotPreview(value);
    return;
  }
  if (command === 'check' && !value) {
    await checkPreview();
    return;
  }
  throw new Error('usage: node scripts/docs/preview.mjs check | snapshot <commit>');
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await main();
}
