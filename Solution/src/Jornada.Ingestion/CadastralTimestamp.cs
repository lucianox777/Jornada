using System.Text.Json;
using System.Text.Json.Serialization;
using System.Text.RegularExpressions;

namespace Jornada.Ingestion;

public static partial class CadastralTimestamp
{
    // DATETIMEOFFSET(7) preserves up to seven fractional digits. Never infer a zone.
    [GeneratedRegex(@"\A[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,7})?(?:Z|[+-][0-9]{2}:[0-9]{2})\z", RegexOptions.CultureInvariant)]
    private static partial Regex TimestampPattern();

    internal static DateTimeOffset Read(JsonElement value)
    {
        if (value.ValueKind != JsonValueKind.String ||
            value.GetString() is not { } text || !TimestampPattern().IsMatch(text) ||
            !value.TryGetDateTimeOffset(out var result))
            throw new InvalidDataException("Informe o carimbo ISO 8601 completo, com hora e fuso.");
        return result;
    }

    public static DateTimeOffset ReadPerson(JsonElement person, DateTimeOffset packageTime)
    {
        if (person.ValueKind != JsonValueKind.Object || !person.TryGetProperty("dataReferenciaCadastral", out var field))
            throw new InvalidDataException("dataReferenciaCadastral obrigatória em pessoas.jsonl.");
        var result = Read(field);
        if (result > packageTime)
            throw new InvalidDataException("dataReferenciaCadastral posterior à dataReferencia da entrega.");
        return result;
    }

    internal sealed class ManifestConverter : JsonConverter<DateTimeOffset>
    {
        public override DateTimeOffset Read(ref Utf8JsonReader reader, Type type, JsonSerializerOptions options)
        {
            if (reader.TokenType != JsonTokenType.String || reader.GetString() is not { } text ||
                !TimestampPattern().IsMatch(text) || !reader.TryGetDateTimeOffset(out var value))
                throw new JsonException("dataReferencia exige carimbo ISO 8601 completo com fuso.");
            return value;
        }

        public override void Write(Utf8JsonWriter writer, DateTimeOffset value, JsonSerializerOptions options) =>
            writer.WriteStringValue(value);
    }
}
