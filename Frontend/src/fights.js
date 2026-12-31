import Papa from 'papaparse'

const shortDate = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' })
const fullDate = new Intl.DateTimeFormat('en-US', { dateStyle: 'long' })

function number(value) {
  const text = value?.replace('%', '').trim()
  return text && Number.isFinite(+text) ? +text : null
}

function toCm(value) {
  const parts = value?.match(/^(?:(\d+)'\s*)?(\d+(?:\.\d+)?)"$/)
  if (!parts) return null
  return Math.round((Number(parts[1] || 0) * 12 + Number(parts[2])) * 2.54)
}

function toInches(value) {
  const parts = value?.match(/^(?:(\d+)'\s*)?(\d+(?:\.\d+)?)"$/)
  if (!parts) return null
  return Number(parts[1] || 0) * 12 + Number(parts[2])
}

function percent(value) {
  const parsed = number(value)
  return parsed == null ? null : parsed / 100
}

function ageAt(dateValue, birthValue) {
  if (!dateValue || !birthValue) return null
  const date = new Date(dateValue)
  const birth = new Date(birthValue)
  if (Number.isNaN(date.getTime()) || Number.isNaN(birth.getTime())) return null
  let age = date.getUTCFullYear() - birth.getUTCFullYear()
  const beforeBirthday =
    date.getUTCMonth() < birth.getUTCMonth() ||
    (date.getUTCMonth() === birth.getUTCMonth() && date.getUTCDate() < birth.getUTCDate())
  if (beforeBirthday) age--
  return age > 0 ? age : null
}

function readFighter(row, side, eventDate) {
  const name = row[side + '_name'].trim()
  const [first, ...last] = name.split(/\s+/)
  const stat = field => row[side + '_f_' + field]
  const wins = number(stat('wins'))
  const losses = number(stat('losses'))
  const draws = number(stat('draws'))
  const total = wins + losses + draws
  const height = stat('height')
  const reach = stat('reach')

  return {
    name,
    given: last.length ? first : '',
    surname: last.length ? last.join(' ') : first,
    photo: row[side + '_image'],
    record: [wins, losses, draws].map(value => value ?? '–').join('–'),
    rate: total && ![wins, losses, draws].includes(null) ? Math.round(100 * wins / total) : null,
    height: toCm(height),
    reach: toCm(reach),
    strikes: number(stat('sig_strikes_per_min')),
    precision: number(stat('sig_strikes_accuracy')),
    defense: number(stat('takedown_defense')),
    absorbed: number(stat('sig_absorbed_per_min')),
    strikeDefense: number(stat('sig_strikes_defence')),
    takedowns: number(stat('avg_takedown_per_fight')),
    takedownAccuracy: number(stat('takedown_acc')),
    submissions: number(stat('avg_sub_attempt_per_15mins')),
    predictionStats: {
      fighter_id: row[side + '_id'] || null,
      wins: wins ?? 0,
      losses: losses ?? 0,
      draws: draws ?? 0,
      age: ageAt(eventDate, stat('date_of_birth')),
      height: toInches(height),
      reach: toInches(reach),
      stance: stat('stance') || null,
      sig_str_acc: percent(stat('sig_strikes_accuracy')),
      takedown_def: percent(stat('takedown_defense')),
      sig_str_per_min: number(stat('sig_strikes_per_min')),
      sig_str_abs_per_min: number(stat('sig_absorbed_per_min')),
      sig_str_def: percent(stat('sig_strikes_defence')),
      takedowns_per_fight: number(stat('avg_takedown_per_fight')),
      takedown_acc: percent(stat('takedown_acc')),
      sub_atts_per_15_mins: number(stat('avg_sub_attempt_per_15mins')),
    },
  }
}

export function readEvents(csv) {
  const { data, errors } = Papa.parse(csv, { header: true, skipEmptyLines: 'greedy' })
  if (errors.length) throw new Error('Invalid fight card data.')
  const events = new Map()
  for (const row of data) {
    if (!row.event_id || !row.red_name || !row.blue_name) continue
    if (!events.has(row.event_id)) {
      const date = new Date(row.date)
      const city = row.city || row.location?.split(',')[0]
      const number = row.name.match(/^UFC \d+\b/)?.[0]
      const label = number || 'UFC ' + (city?.replace(/ Olympic Park$/, '') || 'Fight Night')
      events.set(row.event_id, {
        id: row.event_id,
        name: row.name,
        label,
        date,
        shortDate: shortDate.format(date),
        fullDate: fullDate.format(date),
        venue: row.venue,
        city,
        fights: [],
      })
    }

    const event = events.get(row.event_id)
    const main = event.fights.length === 0
    event.fights.push({
      id: row.fight_id || row.red_id + '-' + row.blue_id,
      main,
      card: row.card || '',
      weight: row.weightclass || 'Openweight',
      location: row.location || null,
      fighters: [
        readFighter(row, 'red', row.date),
        readFighter(row, 'blue', row.date),
      ],
      prediction: null,
    })
  }
  return [...events.values()].sort((a, b) => a.date - b.date)
}
