import { useState, type FormEvent } from "react";
import {
  Loader2,
  Search,
  Star,
  MapPin,
  DollarSign,
  Globe,
  Calendar,
  Stethoscope,
} from "lucide-react";
import { searchProviders, type Provider } from "../lib/api";

/* ── constants ───────────────────────────────────────────────────────── */

const SPECIALTIES = [
  "Cardiology",
  "Orthopedics",
  "Neurology",
  "Pulmonology",
  "Endocrinology",
  "General Medicine",
  "Urgent Care",
];

/* ── helpers ─────────────────────────────────────────────────────────── */

function Stars({ rating }: { rating: number }) {
  return (
    <span className="inline-flex items-center gap-0.5">
      {[1, 2, 3, 4, 5].map((n) => (
        <Star
          key={n}
          className={`w-3.5 h-3.5 ${
            n <= Math.round(rating)
              ? "fill-yellow-400 text-yellow-400"
              : "text-slate-300"
          }`}
        />
      ))}
      <span className="ml-1 text-xs text-slate-500">
        {rating > 0 ? rating.toFixed(1) : "N/A"}
      </span>
    </span>
  );
}

/* ── component ───────────────────────────────────────────────────────── */

export default function ProvidersPage() {
  const [specialty, setSpecialty] = useState(SPECIALTIES[0]);
  const [insuranceNetwork, setInsuranceNetwork] = useState("");
  const [city, setCity] = useState("");
  const [maxFee, setMaxFee] = useState("");
  const [providers, setProviders] = useState<Provider[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  const handleSearch = async (e: FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setSearched(true);
    try {
      const params: Parameters<typeof searchProviders>[0] = { specialty };
      if (insuranceNetwork.trim()) params.insurance_network = insuranceNetwork.trim();
      if (city.trim()) params.city = city.trim();
      if (maxFee && Number(maxFee) > 0) params.max_fee = Number(maxFee);
      const data = await searchProviders(params);
      setProviders(data);
    } catch {
      setProviders([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <div className="p-2 bg-blue-100 rounded-lg">
          <Stethoscope className="w-5 h-5 text-blue-600" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Find a Provider
          </h1>
          <p className="text-sm text-slate-500">
            Search healthcare providers by specialty, insurance, and location
          </p>
        </div>
      </div>

      {/* Search form */}
      <form
        onSubmit={handleSearch}
        className="bg-white rounded-xl shadow-sm border border-gray-200 p-6"
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Specialty */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Specialty
            </label>
            <select
              value={specialty}
              onChange={(e) => setSpecialty(e.target.value)}
              className="w-full text-sm border border-slate-300 rounded-lg px-3 py-2 text-slate-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              {SPECIALTIES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          {/* Insurance */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Insurance Network
            </label>
            <input
              type="text"
              value={insuranceNetwork}
              onChange={(e) => setInsuranceNetwork(e.target.value)}
              placeholder="e.g. Blue Cross"
              className="w-full text-sm border border-slate-300 rounded-lg px-3 py-2 text-slate-700 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          {/* City */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              City
            </label>
            <input
              type="text"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              placeholder="e.g. Austin"
              className="w-full text-sm border border-slate-300 rounded-lg px-3 py-2 text-slate-700 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          {/* Max Fee */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Max Fee ($)
            </label>
            <input
              type="number"
              min="0"
              value={maxFee}
              onChange={(e) => setMaxFee(e.target.value)}
              placeholder="e.g. 200"
              className="w-full text-sm border border-slate-300 rounded-lg px-3 py-2 text-slate-700 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>

        <div className="mt-4 flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 px-5 py-2 text-sm font-medium rounded-lg bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50"
          >
            {loading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Search className="w-4 h-4" />
            )}
            Search
          </button>
        </div>
      </form>

      {/* Results */}
      {loading ? (
        <div className="flex items-center justify-center h-48">
          <Loader2 className="w-7 h-7 animate-spin text-blue-600" />
        </div>
      ) : !searched ? null : providers.length === 0 ? (
        <div className="flex flex-col items-center justify-center h-48 text-slate-400">
          <Stethoscope className="w-10 h-10 mb-3" />
          <p className="text-sm">
            No providers found. Try adjusting your search criteria.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {providers.map((prov) => (
            <div
              key={prov.id}
              className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 flex flex-col"
            >
              {/* Name & specialty */}
              <div className="mb-3">
                <h3 className="text-base font-semibold text-slate-800">
                  {prov.name}
                </h3>
                <p className="text-sm text-blue-600">{prov.specialty}</p>
                {prov.facility && (
                  <p className="text-xs text-slate-500 mt-0.5">
                    {prov.facility}
                  </p>
                )}
              </div>

              {/* Rating & fee */}
              <div className="flex items-center justify-between mb-3">
                <Stars rating={prov.average_rating} />
                <span className="flex items-center gap-1 text-sm font-medium text-slate-700">
                  <DollarSign className="w-3.5 h-3.5 text-slate-400" />
                  {prov.consultation_fee > 0
                    ? `$${prov.consultation_fee}`
                    : "N/A"}
                </span>
              </div>

              {/* Insurance tags */}
              {prov.insurance_networks.length > 0 && (
                <div className="flex flex-wrap gap-1.5 mb-3">
                  {prov.insurance_networks.map((net) => (
                    <span
                      key={net}
                      className="text-[11px] font-medium bg-blue-50 text-blue-700 px-2 py-0.5 rounded-full"
                    >
                      {net}
                    </span>
                  ))}
                </div>
              )}

              {/* Meta */}
              <div className="space-y-1 text-xs text-slate-500 mb-4">
                {prov.city && (
                  <p className="flex items-center gap-1.5">
                    <MapPin className="w-3.5 h-3.5" />
                    {[prov.city, prov.state].filter(Boolean).join(", ")}
                  </p>
                )}
                {prov.languages.length > 0 && (
                  <p className="flex items-center gap-1.5">
                    <Globe className="w-3.5 h-3.5" />
                    {prov.languages.join(", ")}
                  </p>
                )}
                {prov.availability.length > 0 && (
                  <p className="flex items-center gap-1.5">
                    <Calendar className="w-3.5 h-3.5" />
                    {prov.availability
                      .map(
                        (a) =>
                          `${a.day_of_week.charAt(0).toUpperCase() + a.day_of_week.slice(1, 3)} ${a.start_time}-${a.end_time}`
                      )
                      .join(", ")}
                  </p>
                )}
              </div>

              {/* CTA */}
              <div className="mt-auto">
                <button className="w-full text-sm font-medium py-2 rounded-lg border border-blue-600 text-blue-600 hover:bg-blue-50 transition-colors">
                  Book Appointment
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
