import { useEffect, useState } from 'react'
import { Star, GitFork, ExternalLink } from 'lucide-react'
import { SiGithub } from '@icons-pack/react-simple-icons'
import type { FeaturedProject } from '../../types/content'
import ScrollReveal from '../ui/ScrollReveal'

interface ProjectsProps {
    featured: FeaturedProject[]
}

interface GitHubRepo {
    name: string
    description: string | null
    html_url: string
    homepage: string | null
    stargazers_count: number
    forks_count: number
    language: string | null
    topics: string[]
    image_url?: string
    is_fallback?: boolean
}

const LANG_COLORS: Record<string, string> = {
    Python: '#3572A5',
    TypeScript: '#3178C6',
    JavaScript: '#F1E05A',
    C: '#555555',
    'C++': '#F34B7D',
    Java: '#B07219',
    Rust: '#DEA584',
    Go: '#00ADD8',
    'Jupyter Notebook': '#DA5B0B',
    HTML: '#E34C26',
    CSS: '#563D7C',
    Shell: '#89E051',
}

const DEFAULT_PUBLIC_REPO_COUNT = 46

export default function Projects({ featured }: ProjectsProps) {
    const [repos, set_repos] = useState<GitHubRepo[]>([])
    const [loading, set_loading] = useState(true)
    const [public_repo_count, set_public_repo_count] = useState<number>(DEFAULT_PUBLIC_REPO_COUNT)
    const [modal_image, set_modal_image] = useState<{ title: string; url: string } | null>(null)

    useEffect(() => {
        if (!modal_image) return
        const handle_keydown = (event: KeyboardEvent) => {
            if (event.key === 'Escape') {
                set_modal_image(null)
            }
        }
        window.addEventListener('keydown', handle_keydown)
        return () => window.removeEventListener('keydown', handle_keydown)
    }, [modal_image])

    useEffect(() => {
        fetch('https://api.github.com/users/Schryzon', {
            headers: { Accept: 'application/vnd.github+json' },
        })
            .then(r => (r.ok ? r.json() : null))
            .then(data => {
                if (typeof data?.public_repos === 'number' && data.public_repos > 0) {
                    set_public_repo_count(data.public_repos)
                }
            })
            .catch(() => null)
    }, [])

    useEffect(() => {
        Promise.all(
            featured.map(f => {
                const repo_path = f.repo.includes('/') ? f.repo : `Schryzon/${f.repo}`
                const preview_url = f.image_url || `https://opengraph.githubassets.com/1/${repo_path}`
                return fetch(`https://api.github.com/repos/${repo_path}`, {
                    headers: { Accept: 'application/vnd.github+json' },
                })
                    .then(r => (r.ok ? r.json() : null))
                    .catch(() => null)
                    .then(data => {
                        if (data) {
                            return {
                                ...data,
                                image_url: preview_url,
                                is_fallback: false
                            } as GitHubRepo
                        } else {
                            // construct fallback object from local data if api rate limited or offline
                            return {
                                name: f.repo.includes('/') ? f.repo.split('/')[1] : f.repo,
                                description: f.description_override || null,
                                html_url: `https://github.com/${repo_path}`,
                                homepage: null,
                                stargazers_count: 0,
                                forks_count: 0,
                                language: f.tags[0] || null,
                                topics: f.tags,
                                image_url: preview_url,
                                is_fallback: true
                            } as GitHubRepo
                        }
                    })
            })
        )
            .then(results => {
                set_repos(results as GitHubRepo[])
                set_loading(false)
            })
            .catch(() => {
                // compile static fallbacks for all repositories if promise fails
                const fallbacks = featured.map(f => {
                    const repo_path = f.repo.includes('/') ? f.repo : `Schryzon/${f.repo}`
                    return {
                        name: f.repo.includes('/') ? f.repo.split('/')[1] : f.repo,
                        description: f.description_override || null,
                        html_url: `https://github.com/${repo_path}`,
                        homepage: null,
                        stargazers_count: 0,
                        forks_count: 0,
                        language: f.tags[0] || null,
                        topics: f.tags,
                        image_url: f.image_url || `https://opengraph.githubassets.com/1/${repo_path}`,
                        is_fallback: true
                    }
                })
                set_repos(fallbacks)
                set_loading(false)
            })
    }, [featured])

    const [search_query, set_search_query] = useState('')
    const [selected_tag, set_selected_tag] = useState<string | null>(null)

    const find_featured = (repo_name: string) =>
        featured.find(f => f.repo === repo_name || f.repo.endsWith(`/${repo_name}`))

    const get_description = (repo_name: string, api_desc: string | null) => {
        const override = find_featured(repo_name)?.description_override
        return override || api_desc || 'No description available.'
    }

    const get_tags = (repo_name: string, lang: string | null, topics: string[]) => {
        const override_tags = find_featured(repo_name)?.tags || []
        return override_tags.length > 0 ? override_tags : [...topics, lang].filter(Boolean) as string[]
    }

    // Extract top distinct tags to filter by
    const all_tags = Array.from(
        new Set(
            repos.flatMap(repo => get_tags(repo.name, repo.language, repo.topics))
        )
    ).slice(0, 10)

    const filtered_repos = repos.filter(repo => {
        const query = search_query.toLowerCase().trim()
        const tags = get_tags(repo.name, repo.language, repo.topics)
        const tag_matches = !selected_tag || tags.includes(selected_tag)

        if (!query) return tag_matches

        // Fuzzy match: check if characters of search query appear in sequence
        const fuzzy_match = (text: string, search: string) => {
            let search_idx = 0
            const text_lower = text.toLowerCase()
            for (let i = 0; i < text_lower.length && search_idx < search.length; i++) {
                if (text_lower[i] === search[search_idx]) {
                    search_idx++
                }
            }
            return search_idx === search.length
        }

        const name = repo.name.toLowerCase()
        const desc = get_description(repo.name, repo.description).toLowerCase()
        const tag_list = tags.map(t => t.toLowerCase())

        const is_direct_match = name.includes(query) || desc.includes(query) || tag_list.some(t => t.includes(query))
        const is_fuzzy_match = fuzzy_match(name, query) || fuzzy_match(desc, query) || tag_list.some(t => fuzzy_match(t, query))

        return (is_direct_match || is_fuzzy_match) && tag_matches
    })

    return (
        <section className="section" id="projects">
            <div className="container">
                <ScrollReveal>
                    <h2 className="section-title">Projects</h2>
                    <p className="section-subtitle">Things I built, whether I was bored or assigned</p>
                </ScrollReveal>

                {loading && (
                    <div className="projects-loading">
                        <span>Fetching repos from GitHub API...</span>
                    </div>
                )}

                {!loading && (
                    <>
                        <ScrollReveal delay={0.05}>
                            <div style={{
                                display: 'flex',
                                flexDirection: 'column',
                                gap: '1rem',
                                marginBottom: '2.5rem',
                                maxWidth: '600px',
                                margin: '0 auto 2.5rem'
                            }}>
                                <input
                                    type="text"
                                    placeholder="Search projects by name or description..."
                                    value={search_query}
                                    onChange={e => set_search_query(e.target.value)}
                                    className="form-input"
                                    style={{
                                        background: 'rgba(15, 15, 26, 0.6)',
                                        border: '1px solid var(--border-subtle)',
                                        borderRadius: 'var(--radius-sm)',
                                        padding: '0.7rem 1rem'
                                    }}
                                />
                                
                                <div style={{
                                    display: 'flex',
                                    flexWrap: 'wrap',
                                    gap: '0.4rem',
                                    justifyContent: 'center'
                                }}>
                                    <button
                                        onClick={() => set_selected_tag(null)}
                                        className="tag"
                                        style={{
                                            cursor: 'pointer',
                                            background: !selected_tag ? 'var(--accent-primary)' : 'rgba(155, 89, 230, 0.05)',
                                            color: !selected_tag ? 'white' : 'var(--accent-bright)',
                                            border: !selected_tag ? '1px solid var(--accent-primary)' : '1px solid rgba(155, 89, 230, 0.15)',
                                            transition: 'all 0.25s ease'
                                        }}
                                    >
                                        All
                                    </button>
                                    {all_tags.map(tag => (
                                        <button
                                            key={tag}
                                            onClick={() => set_selected_tag(tag === selected_tag ? null : tag)}
                                            className="tag"
                                            style={{
                                                cursor: 'pointer',
                                                background: tag === selected_tag ? 'var(--accent-primary)' : 'rgba(155, 89, 230, 0.05)',
                                                color: tag === selected_tag ? 'white' : 'var(--accent-bright)',
                                                border: tag === selected_tag ? '1px solid var(--accent-primary)' : '1px solid rgba(155, 89, 230, 0.15)',
                                                transition: 'all 0.25s ease'
                                            }}
                                        >
                                            {tag}
                                        </button>
                                    ))}
                                </div>
                            </div>
                        </ScrollReveal>

                        {filtered_repos.length === 0 && (
                            <div style={{ textAlign: 'center', padding: '3rem 1.5rem', color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
                                No projects match your search criteria.
                            </div>
                        )}

                        {filtered_repos.length > 0 && (
                            <div className="projects-grid">
                                {filtered_repos.map((repo, i) => (
                                    <ScrollReveal key={repo.name} delay={i * 0.08}>
                                        <article className="glass-card project-card">
                                            {repo.image_url && (
                                                <div
                                                    className="project-media-banner"
                                                    onClick={() => set_modal_image({ title: repo.name, url: repo.image_url! })}
                                                    role="button"
                                                    tabIndex={0}
                                                    onKeyDown={e => { if (e.key === 'Enter') set_modal_image({ title: repo.name, url: repo.image_url! }) }}
                                                >
                                                    <img
                                                        src={repo.image_url}
                                                        alt={`${repo.name} media preview`}
                                                        loading="lazy"
                                                        onError={(e) => { (e.currentTarget.parentElement as HTMLElement).style.display = 'none'; }}
                                                    />
                                                    <div className="project-media-overlay">
                                                        <span>&oplus; Preview Media</span>
                                                    </div>
                                                </div>
                                            )}

                                            <div className="project-header">
                                                <div className="project-name">{repo.name}</div>
                                                <div className="project-links">
                                                    <a
                                                        href={repo.html_url}
                                                        target="_blank"
                                                        rel="noopener noreferrer"
                                                        className="project-link"
                                                        aria-label={`View ${repo.name} on GitHub`}
                                                    >
                                                        <SiGithub size={17} />
                                                    </a>
                                                    {repo.homepage && (
                                                        <a
                                                            href={repo.homepage}
                                                            target="_blank"
                                                            rel="noopener noreferrer"
                                                            className="project-link"
                                                            aria-label={`Visit ${repo.name} live site`}
                                                        >
                                                            <ExternalLink size={17} />
                                                        </a>
                                                    )}
                                                </div>
                                            </div>

                                            <p className="project-description">
                                                {get_description(repo.name, repo.description)}
                                            </p>

                                            <div className="project-tags">
                                                {get_tags(repo.name, repo.language, repo.topics).slice(0, 5).map(tag => (
                                                    <span key={tag} className="tag">{tag}</span>
                                                ))}
                                            </div>

                                            <div className="project-meta">
                                                {repo.language && (
                                                    <div className="project-stat">
                                                        <span
                                                            className="project-lang-dot"
                                                            style={{ background: LANG_COLORS[repo.language] || '#888' }}
                                                        />
                                                        {repo.language}
                                                    </div>
                                                )}
                                                {!repo.is_fallback && (
                                                    <div className="project-stats">
                                                        <div className="project-stat">
                                                            <Star size={13} />
                                                            {repo.stargazers_count}
                                                        </div>
                                                        <div className="project-stat">
                                                            <GitFork size={13} />
                                                            {repo.forks_count}
                                                        </div>
                                                    </div>
                                                )}
                                            </div>
                                        </article>
                                    </ScrollReveal>
                                ))}
                            </div>
                        )}
                    </>
                )}

                <ScrollReveal delay={0.3}>
                    <div style={{ textAlign: 'center', marginTop: '2.5rem' }}>
                        <a
                            href="https://github.com/Schryzon?tab=repositories"
                            target="_blank"
                            rel="noopener noreferrer"
                            className="btn btn-outline"
                        >
                            <SiGithub size={16} />
                            View all {public_repo_count} repositories
                        </a>
                    </div>
                </ScrollReveal>
            </div>

            {/* Modal Lightbox for Media Preview */}
            {modal_image && (
                <div
                    className="media-modal-backdrop"
                    onClick={() => set_modal_image(null)}
                >
                    <div
                        className="media-modal-content"
                        onClick={e => e.stopPropagation()}
                    >
                        <div className="media-modal-header">
                            <span className="media-modal-title">{modal_image.title} &mdash; Media Preview</span>
                            <button
                                className="media-modal-close"
                                onClick={() => set_modal_image(null)}
                                aria-label="Close media preview"
                            >
                                &times;
                            </button>
                        </div>
                        <div className="media-modal-body">
                            <img src={modal_image.url} alt={`${modal_image.title} preview`} />
                        </div>
                    </div>
                </div>
            )}
        </section>
    )
}
