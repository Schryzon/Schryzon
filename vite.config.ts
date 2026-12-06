import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'

interface Content_Snapshot {
    hero: {
        name: string
        handle: string
        location: string
        taglines: string[]
    }
    about: {
        bio: string[]
    }
    skills: Array<{
        category: string
        skills: Array<{ name: string }>
    }>
    featured_projects: Array<{
        repo: string
        description_override?: string
        tags: string[]
    }>
    experience: Array<{
        org: string
        role: string
        period: string
        description: string
    }>
    education: Array<{
        university: string
        degree: string
        field: string
        period: string
        gpa?: string
    }>
    social_links: Array<{
        url: string
        label: string
    }>
}

function escape_html(value: string): string {
    return value
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;')
}

function build_seo_snapshot_html(): string {
    const raw = readFileSync(resolve(__dirname, 'src/data/content.json'), 'utf-8')
    const data = JSON.parse(raw) as Content_Snapshot

    const bio_html = data.about.bio
        .map((paragraph) => `<p>${escape_html(paragraph)}</p>`)
        .join('')

    const skills_html = data.skills
        .map((group) => {
            const names = group.skills.map((skill) => escape_html(skill.name)).join(', ')
            return `<li><strong>${escape_html(group.category)}:</strong> ${names}</li>`
        })
        .join('')

    const projects_html = data.featured_projects
        .map((project) => {
            const repo_name = escape_html(project.repo)
            const desc = project.description_override ? ` - ${escape_html(project.description_override)}` : ''
            return `<li><a href="https://github.com/Schryzon/${encodeURIComponent(project.repo)}">${repo_name}</a>${desc}</li>`
        })
        .join('')

    const experience_html = data.experience
        .slice(0, 8)
        .map(
            (item) =>
                `<li><strong>${escape_html(item.role)}</strong> at ${escape_html(item.org)} (${escape_html(item.period)}): ${escape_html(item.description)}</li>`
        )
        .join('')

    const education_html = data.education
        .map((item) => {
            const gpa = item.gpa ? ` (GPA ${escape_html(item.gpa)})` : ''
            return `<li><strong>${escape_html(item.university)}</strong> - ${escape_html(item.degree)} in ${escape_html(item.field)} (${escape_html(item.period)})${gpa}</li>`
        })
        .join('')

    const links_html = data.social_links
        .map((link) => `<li><a href="${escape_html(link.url)}">${escape_html(link.label)}</a></li>`)
        .join('')

    return [
        '<main style="background:#080810;color:#e8e8f0;font-family:Inter,system-ui,sans-serif;max-width:960px;margin:0 auto;padding:3rem 1.5rem;line-height:1.6">',
        `<header><h1>${escape_html(data.hero.name)} (${escape_html(data.hero.handle)})</h1>`,
        `<p>Cloud, DevOps, Backend, and Machine Learning Engineer based in ${escape_html(data.hero.location)}.</p></header>`,
        `<section aria-label="About"><h2>About</h2>${bio_html}</section>`,
        `<section aria-label="Skills"><h2>Tech Stack</h2><ul>${skills_html}</ul></section>`,
        `<section aria-label="Projects"><h2>Featured Projects</h2><ul>${projects_html}</ul></section>`,
        `<section aria-label="Experience"><h2>Experience</h2><ul>${experience_html}</ul></section>`,
        `<section aria-label="Education"><h2>Education</h2><ul>${education_html}</ul></section>`,
        `<footer aria-label="Links"><h2>Links</h2><ul>${links_html}</ul></footer>`,
        '</main>',
    ].join('')
}

function seo_snapshot_plugin(): Plugin {
    return {
        name: 'seo-snapshot-plugin',
        apply: 'build',
        transformIndexHtml(html: string): string {
            const build_iso_utc = new Date().toISOString().replace(/\.\d{3}Z$/, 'Z')
            return html
                .replace('<!--SEO_SNAPSHOT-->', build_seo_snapshot_html())
                .replace(/"dateModified":\s*"[^"]+"/, `"dateModified": "${build_iso_utc}"`)
        },
    }
}

export default defineConfig({
    plugins: [react(), seo_snapshot_plugin()],
    base: '/Schryzon/',
    resolve: {
        alias: {
            '@': resolve(__dirname, './src'),
        },
    },
    build: {
        outDir: 'dist',
        sourcemap: false,
    },
})
