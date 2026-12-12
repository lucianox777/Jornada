using System.Data;
using System.Data.Common;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using Jornada.Operational.Sql;

namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit")]
public sealed class BlockingProjectionJsonDigestTests
{
    // Exercise the private byte-format primitive, never an authorization or
    // publication primitive. Physical RF1936 also checks the original SQL oracle.
    private static Task<string> Hash(DbDataReader reader) => (Task<string>)
        typeof(BlockingProjectionPersistence).GetMethod("HashSqlJsonUtf16Async",
            BindingFlags.NonPublic|BindingFlags.Static)!.Invoke(null,[reader,CancellationToken.None])!;

    private static async Task<string> HashChunks(params string?[] chunks)
    {
        using var table=new DataTable();table.Columns.Add("json",typeof(char[]));
        foreach (var chunk in chunks) table.Rows.Add((object?)chunk?.ToCharArray()??DBNull.Value);
        using var reader=table.CreateDataReader();return await Hash(reader);
    }

    [Test]
    public async Task Chunk_and_buffer_boundaries_preserve_original_UTF16LE_including_surrogate_pairs()
    {
        var json="[\""+new string('x',8189)+"😀é東京\\\\x\\n\"]";
        var expected=Convert.ToHexString(SHA256.HashData(Encoding.Unicode.GetBytes(json)));
        foreach (var width in new[]{1,2,17,8191,8192,100000})
        {
            var chunks=Enumerable.Range(0,(json.Length+width-1)/width)
                .Select(i=>json.Substring(i*width,Math.Min(width,json.Length-i*width))).ToArray();
            Assert.That(await HashChunks(chunks),Is.EqualTo(expected),"UTF-16 split width "+width);
        }
    }

    [Test]
    public async Task Raw_code_units_are_not_replaced_by_encoding_fallback()
    {
        var json="[\""+'\uD800'+"\"]";
        var bytes=json.SelectMany(c=>new[]{(byte)c,(byte)(c>>8)}).ToArray();
        Assert.That(await HashChunks(json.Select(c=>c.ToString()).ToArray()),
            Is.EqualTo(Convert.ToHexString(SHA256.HashData(bytes))));
    }

    [Test]
    public async Task Empty_query_retains_original_COALESCE_and_malformed_result_shapes_fail_closed()
    {
        Assert.That(await HashChunks(),Is.EqualTo(
            Convert.ToHexString(SHA256.HashData(Encoding.Unicode.GetBytes("[]")))));
        Assert.ThrowsAsync<InvalidDataException>((Func<Task>)(()=>HashChunks((string?)null)));
        Assert.ThrowsAsync<InvalidDataException>((Func<Task>)(()=>HashChunks("")));
        using var first=new DataTable();first.Columns.Add("json",typeof(char[]));first.Rows.Add((object)"[]".ToCharArray());
        using var extra=first.Copy();
        using var reader=new DataTableReader([first,extra]);
        Assert.ThrowsAsync<InvalidDataException>((Func<Task>)(()=>Hash(reader)));
    }
}
