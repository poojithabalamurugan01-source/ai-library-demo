import { ActionButton, PlatformChip, Rating, Tag, TypeChip } from './Bits.jsx'

function ItemRow({ item, onSelect, onAction }) {
  return (
    <li className="item-row">
      <div className="item-main">
        <div className="chips">
          <TypeChip type={item.type} label={item.type_label} />
          <PlatformChip platform={item.platform} label={item.platform_label} />
          {!item.has_access && <span className="tag tag-locked">Access needed</span>}
          {item.tags.map((t) => (
            <Tag key={t.key} tag={t} />
          ))}
        </div>
        <h3>
          <button type="button" className="link-title" onClick={() => onSelect(item.id)}>
            {item.name}
          </button>
        </h3>
        <p className="desc">{item.description}</p>
        <p className="meta">
          <Rating rating={item.rating} count={item.rating_count} />
          <span className="muted">
            {item.uses} uses · {item.department}
          </span>
        </p>
      </div>
      <div className="item-actions">
        <ActionButton action={item.action} onClick={() => onAction(item)} />
        <button type="button" className="btn btn-ghost" onClick={() => onSelect(item.id)}>
          Details
        </button>
      </div>
    </li>
  )
}

export default function ItemList({ result, filters, onSelect, onAction, onShowAll, onSort }) {
  const searching = filters.q.trim() !== ''
  return (
    <div className="list">
      {!searching && result.recent.length > 0 && (
        <section aria-label="Recently used" className="recent">
          <h2 className="section-label">Recently used</h2>
          <div className="recent-row">
            {result.recent.map((item) => (
              <button key={item.id} type="button" className="recent-card" onClick={() => onSelect(item.id)}>
                <span className="recent-name">{item.name}</span>
                <span className="muted">
                  {item.type_label} · {item.platform_label}
                </span>
              </button>
            ))}
          </div>
        </section>
      )}

      <div className="list-head">
        <h2 className="section-label">
          {searching ? `${result.items.length} result${result.items.length === 1 ? '' : 's'} for "${filters.q}"` : 'Browse the library'}
        </h2>
        {/* The API lists the sort choices and does the ordering. */}
        <div className="sort" role="group" aria-label="Sort by">
          <span className="muted">Sort by</span>
          {result.sorts.map((s) => (
            <button
              key={s.key}
              type="button"
              className={`sort-pill${result.sort === s.key ? ' sort-on' : ''}`}
              aria-pressed={result.sort === s.key}
              onClick={() => onSort(s.key)}
            >
              {s.label}
            </button>
          ))}
        </div>
      </div>

      {result.items.length === 0 && <p className="empty">Nothing matches yet. Try fewer words or clear a filter.</p>}

      <ul className="items">
        {result.items.map((item) => (
          <ItemRow key={item.id} item={item} onSelect={onSelect} onAction={onAction} />
        ))}
      </ul>

      {result.hidden_count > 0 && (
        <p className="hidden-note">
          {result.hidden_count} more on AI tools you can't use yet.{' '}
          <button type="button" className="link" onClick={onShowAll}>
            Show them
          </button>
        </p>
      )}
    </div>
  )
}
