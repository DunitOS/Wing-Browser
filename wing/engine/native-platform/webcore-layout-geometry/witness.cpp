#include "config.h"
#include "LayoutUnit.h"
#include "LayoutRect.h"
#include "FloatRect.h"
#include "FloatQuad.h"
#include "IntRect.h"
#include "Region.h"
#include "AffineTransform.h"
#include "TransformationMatrix.h"
#include <cstdio>
#include <cmath>

#define CHECK(...) do { if (!(__VA_ARGS__)) { std::printf("[GEOMETRY] FAIL line=%d\n", __LINE__); return 1; } ++checks; } while (0)
static bool near(float a, float b) { return std::fabs(a-b)<0.0001f; }
int main()
{
    using namespace WebCore;
    unsigned checks = 0;
    CHECK(LayoutUnit(1.25f).toFloat() == 1.25f);
    CHECK((LayoutUnit(1.25f) + LayoutUnit(2.5f)).toFloat() == 3.75f);
    CHECK(LayoutUnit::fromFloatFloor(-1.1f).toFloat() <= -1.1f);
    CHECK(LayoutUnit::fromFloatCeil(-1.1f).toFloat() >= -1.1f);
    CHECK(near(roundToDevicePixel(LayoutUnit(0.75f), 2), 1.0f));
    LayoutRect l1(1.25f, 2.5f, 10.5f, 6);
    LayoutRect l2(5, 4, 20, 2);
    CHECK(l1.intersects(l2));
    CHECK(intersection(l1, l2) == LayoutRect(5,4,6.75f,2));
    CHECK(enclosingIntRect(l1) == IntRect(1,2,11,7));
    FloatRect f1(1.5f, 2.5f, 8, 6);
    FloatRect f2(4, 5, 9, 6);
    CHECK(intersection(f1,f2) == FloatRect(4,5,5.5f,3.5f));
    CHECK(enclosingIntRect(f1) == IntRect(1,2,9,7));
    CHECK(!f1.intersects(FloatRect(20,20,1,1)));
    IntRect ir(0,0,20,10);
    ir.intersect(IntRect(10,2,20,6));
    CHECK(ir == IntRect(10,2,10,6));
    FloatQuad quad(FloatRect(0,0,10,5));
    CHECK(quad.containsPoint(FloatPoint(2,2)));
    CHECK(!quad.containsPoint(FloatPoint(15,2)));
    CHECK(quad.boundingBox() == FloatRect(0,0,10,5));
    AffineTransform af;
    af.translate(10,20).scale(2,3);
    auto point=af.mapPoint(FloatPoint(4,5));
    CHECK(point == FloatPoint(18,35));
    auto inverse=af.inverse();
    CHECK(inverse && inverse->mapPoint(point) == FloatPoint(4,5));
    auto mapped=af.mapRect(FloatRect(2,3,4,5));
    CHECK(mapped == FloatRect(14,29,8,15));
    TransformationMatrix matrix;
    matrix.translate3d(3,4,5).scale3d(2,3,4);
    auto point3=matrix.mapPoint(FloatPoint3D(1,2,3));
    CHECK(point3 == FloatPoint3D(5,10,17));
    auto inv3=matrix.inverse();
    CHECK(inv3);
    const auto restored=inv3->mapPoint(point3);
    CHECK(near(restored.x(),1) && near(restored.y(),2) && near(restored.z(),3));
    TransformationMatrix rotated;
    rotated.rotate(90);
    auto xy=rotated.mapPoint(FloatPoint(3,4));
    CHECK(near(xy.x(),-4) && near(xy.y(),3));
    Region clip(IntRect(0,0,20,10));
    clip.subtract(Region(IntRect(5,0,10,10)));
    CHECK(clip.contains(IntPoint(1,1)));
    CHECK(!clip.contains(IntPoint(10,1)));
    CHECK(clip.contains(IntPoint(17,1)));
    CHECK(clip.bounds() == IntRect(0,0,20,10));
    clip.intersect(Region(IntRect(0,0,5,10)));
    CHECK(clip.bounds() == IntRect(0,0,5,10));
    std::printf("[GEOMETRY] checks=%u\n",checks);
    std::puts("[GEOMETRY] native layout and transforms PASS");
    return 0;
}
