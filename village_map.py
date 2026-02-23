#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
村落位置地图展示工具
基于folium库展示族谱中村落在地图上的位置及相关信息
"""

import os
import webbrowser
from database import FamilyTreeDB

try:
    import folium
    from folium import plugins
    FOLIUM_AVAILABLE = True
except ImportError:
    FOLIUM_AVAILABLE = False
    print("警告: folium库未安装，无法显示地图")
    print("请运行: pip install folium")


class VillageMapViewer:
    """村落地图查看器"""
    
    def __init__(self, db_path="韦氏山涛_v2.db"):
        """
        初始化村落地图查看器
        
        Args:
            db_path: 数据库文件路径
        """
        self.db = FamilyTreeDB(db_path)
        self.villages = []
        
    def load_villages(self):
        """从数据库加载村落数据"""
        self.villages = self.db.list_villages()
        # 过滤掉没有经纬度的村落
        self.villages = [v for v in self.villages if v.get('latitude') and v.get('longitude')]
        print(f"已加载 {len(self.villages)} 个有位置信息的村落")
        return self.villages
    
    def create_map(self, output_file="village_map.html", map_style="OpenStreetMap"):
        """
        创建村落地图
        
        Args:
            output_file: 输出HTML文件路径
            map_style: 地图样式，可选值：'OpenStreetMap', 'CartoDB positron', 'CartoDB dark_matter'
        """
        if not FOLIUM_AVAILABLE:
            print("错误: folium库不可用，无法创建地图")
            return None
        
        if not self.villages:
            print("警告: 没有可显示的村落数据")
            return None
        
        # 计算地图中心点（所有村落的中心位置）
        # 注意：数据库中latitude字段存的是经度，longitude字段存的是纬度
        avg_lon = sum(v['latitude'] for v in self.villages) / len(self.villages)  # 实际是经度
        avg_lat = sum(v['longitude'] for v in self.villages) / len(self.villages)  # 实际是纬度
        
        # 创建地图对象
        m = folium.Map(
            location=[avg_lat, avg_lon],  # Leaflet期望 [lat, lon] 顺序
            zoom_start=10,
            tiles=map_style,
            prefer_canvas=False  # 使用SVG渲染，兼容性更好
        )
        
        # 添加集群功能（当标记点多时有用）
        marker_cluster = plugins.MarkerCluster().add_to(m)
        
        # 为每个村落添加标记
        for village in self.villages:
            self._add_village_marker(m, village, marker_cluster)
        
        # 保存地图
        m.save(output_file)
        
        # 读取生成的HTML并添加地图初始化后的尺寸调整
        try:
            import re
            with open(output_file, 'r', encoding='utf-8') as f:
                html_content = f.read()
            
            # 查找地图变量名和瓦片层变量名
            map_var_match = re.search(r'var\s+(map_\w+)\s*=', html_content)
            tile_var_match = re.search(r'var\s+(tile_layer_\w+)\s*=', html_content)
            
            if map_var_match:
                map_var_name = map_var_match.group(1)
                tile_var_name = tile_var_match.group(1) if tile_var_match else None
                
                # 添加多个备用瓦片源和自动切换机制
                tile_sources_code = ''
                if tile_var_name:
                    # 定义多个备用瓦片源（已移除腾讯地图）
                    tile_sources_code = f'''
            // 定义多个备用瓦片源（已移除腾讯地图）
            var tileSources = [
                {{
                    name: "OpenStreetMap",
                    url: "https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png",
                    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                }},
                {{
                    name: "OpenStreetMap备用1",
                    url: "https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png",
                    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
                    subdomains: ['a', 'b', 'c']
                }},
                {{
                    name: "CartoDB Positron",
                    url: "https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}{{r}}.png",
                    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
                    subdomains: ['a', 'b', 'c', 'd']
                }},
                {{
                    name: "Stamen Terrain",
                    url: "https://stamen-tiles-{{s}}.a.ssl.fastly.net/terrain/{{z}}/{{x}}/{{y}}{{r}}.png",
                    attribution: 'Map tiles by <a href="http://stamen.com">Stamen Design</a>, <a href="http://creativecommons.org/licenses/by/3.0">CC BY 3.0</a> &mdash; Map data &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
                    subdomains: ['a', 'b', 'c', 'd']
                }}
            ];
            
            // 尝试加载瓦片的函数
            var currentSourceIndex = 0;
            var switchingInProgress = false;
            var errorCount = 0;
            var successCount = 0;
            var loadTimeout = null;
            
            function tryLoadTile(sourceIndex) {{
                if (switchingInProgress) return;
                if (sourceIndex >= tileSources.length) {{
                    console.error("所有瓦片源都加载失败");
                    return;
                }}
                
                switchingInProgress = true;
                currentSourceIndex = sourceIndex;
                errorCount = 0;
                successCount = 0;
                
                var source = tileSources[sourceIndex];
                console.log("尝试加载瓦片源: " + source.name);
                
                var tileLayer = L.tileLayer(source.url, {{
                    attribution: source.attribution,
                    maxZoom: 19,
                    subdomains: source.subdomains || ['a', 'b', 'c']
                }});
                
                // 移除旧的瓦片层
                {map_var_name}.eachLayer(function(layer) {{
                    if (layer instanceof L.TileLayer) {{
                        {map_var_name}.removeLayer(layer);
                    }}
                }});
                
                // 添加新的瓦片层
                tileLayer.addTo({map_var_name});
                
                // 清除之前的超时
                if (loadTimeout) clearTimeout(loadTimeout);
                
                // 设置超时：如果5秒内没有成功加载，尝试下一个源
                loadTimeout = setTimeout(function() {{
                    if (successCount === 0) {{
                        console.warn("瓦片源 " + source.name + " 超时，尝试下一个...");
                        switchingInProgress = false;
                        tryLoadTile(sourceIndex + 1);
                    }}
                }}, 5000);
                
                // 监听加载错误
                var errorHandler = function(error, tile) {{
                    errorCount++;
                    // 如果错误太多，切换到下一个源
                    if (errorCount > 5 && switchingInProgress) {{
                        console.warn("瓦片源 " + source.name + " 错误过多，尝试下一个...");
                        switchingInProgress = false;
                        if (loadTimeout) clearTimeout(loadTimeout);
                        tileLayer.off('tileerror', errorHandler);
                        setTimeout(function() {{
                            tryLoadTile(sourceIndex + 1);
                        }}, 500);
                    }}
                }};
                tileLayer.on('tileerror', errorHandler);
                
                // 监听加载成功
                var successHandler = function() {{
                    successCount++;
                    if (successCount >= 3 && switchingInProgress) {{
                        console.log("瓦片源 " + source.name + " 加载成功");
                        switchingInProgress = false;
                        if (loadTimeout) clearTimeout(loadTimeout);
                        tileLayer.off('tileload', successHandler);
                        tileLayer.off('tileerror', errorHandler);
                    }}
                }};
                tileLayer.on('tileload', successHandler);
            }}
            
            // 移除原有的瓦片层并开始尝试加载
            setTimeout(function() {{
                tryLoadTile(0);
            }}, 500);
'''
                
                # 在脚本末尾添加地图尺寸调整和瓦片源切换代码
                if '</script>' in html_content:
                    # 在最后一个</script>之前添加地图初始化代码
                    map_init_code = f'''
            // 确保地图正确初始化
            setTimeout(function() {{
                if ({map_var_name}) {{
                    {map_var_name}.invalidateSize();
                }}
            }}, 100);
{tile_sources_code}'''
                    # 找到最后一个</script>标签的位置
                    last_script_pos = html_content.rfind('</script>')
                    if last_script_pos != -1:
                        html_content = html_content[:last_script_pos] + map_init_code + html_content[last_script_pos:]
            
            # 写回文件
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(html_content)
        except Exception as e:
            print(f"警告: 无法优化HTML文件: {e}")
        
        print(f"地图已保存到: {output_file}")
        return output_file
    
    def _add_village_marker(self, map_obj, village, marker_cluster=None):
        """
        为单个村落添加地图标记
        
        Args:
            map_obj: folium地图对象
            village: 村落数据字典
            marker_cluster: 可选的标记集群对象
        """
        # 注意：数据库中latitude字段存的是经度，longitude字段存的是纬度
        lon = village['latitude']   # 实际是经度
        lat = village['longitude']  # 实际是纬度
        name = village['name']
        
        # 构建弹出窗口的HTML内容
        popup_html = self._create_popup_html(village)
        popup = folium.Popup(popup_html, max_width=300, min_width=200)
        
        # 确定图标和颜色
        icon = village.get('icon', '🏘️')
        color = village.get('color', '#3388ff')
        
        # 创建自定义图标
        # folium默认使用Glyphicons或FontAwesome图标
        try:
            # 解析颜色决定标记颜色
            color_str = str(color).upper()
            if any(c in color_str for c in ['FF0000', 'FF5722', 'RED', 'F00']):
                marker_color = 'red'
            elif any(c in color_str for c in ['4CAF50', '00FF00', 'GREEN', '0F0']):
                marker_color = 'green'
            elif any(c in color_str for c in ['0000FF', '0099FF', 'BLUE', '00F']):
                marker_color = 'blue'
            elif any(c in color_str for c in ['800080', '9C27B0', 'PURPLE', '8F0']):
                marker_color = 'purple'
            elif any(c in color_str for c in ['FFA500', 'ORANGE']):
                marker_color = 'orange'
            else:
                marker_color = 'blue'
            
            # 使用FontAwesome图标（常用的地图标记图标）
            icon_obj = folium.Icon(
                icon='home',
                prefix='fa',
                color='white',
                icon_color=marker_color
            )
        except:
            # 如果图标设置失败，使用默认图标
            icon_obj = folium.Icon(color='blue', icon='info-sign')
        
        # 添加到地图
        marker = folium.Marker(
            location=[lat, lon],
            popup=popup,
            icon=icon_obj
        )
        marker.add_to(marker_cluster if marker_cluster else map_obj)
        
        # 为标记添加常驻顶部标签（使用独立的 DivIcon 标签，不受聚合影响）
        try:
            label_html = f"""
            <div style=\"position: relative; transform: translate(-50%, -16px); white-space: nowrap; pointer-events: none;\">
                <span style=\"background: rgba(255,255,255,0.8); padding: 1px 4px; border-radius: 3px; border: 1px solid #ccc; font-size: 12px; color: #222;\">{name}</span>
            </div>
            """
            label_icon = folium.DivIcon(html=label_html, icon_size=(0,0), icon_anchor=(0,0), class_name='village-label')
            folium.Marker(
                location=[lat, lon],
                icon=label_icon,
                z_index_offset=1000
            ).add_to(map_obj)
        except Exception:
            pass
        
        # 可选：添加圆圈显示村落范围
        if village.get('population'):
            # 根据人口数量计算圆圈半径
            radius = max(500, min(5000, village['population'] / 10))
            folium.Circle(
                location=[lat, lon],
                radius=radius,
                popup=f"{name} (人口: {village['population']})",
                color=color,
                fill=True,
                fillColor=color,
                fillOpacity=0.2,
                weight=2
            ).add_to(map_obj)
    
    def _create_popup_html(self, village):
        """
        创建村落弹出窗口的HTML内容
        
        Args:
            village: 村落数据字典
            
        Returns:
            HTML字符串
        """
        html = f"""
        <div style="font-family: Arial, sans-serif;">
            <h3 style="margin: 0 0 10px 0; color: #333;">{village['name']}</h3>
            <table style="width: 100%; border-collapse: collapse;">
        """
        
        # 经纬度
        # 注意：数据库中latitude字段存的是经度，longitude字段存的是纬度
        if village.get('latitude') and village.get('longitude'):
            actual_lat = village['longitude']  # 实际是纬度
            actual_lon = village['latitude']   # 实际是经度
            html += f"""
                <tr>
                    <td style="padding: 5px 0; border-bottom: 1px solid #eee;"><strong>位置:</strong></td>
                    <td style="padding: 5px 0; border-bottom: 1px solid #eee; color: #666;">
                        {actual_lat:.4f}°N, {actual_lon:.4f}°E
                    </td>
                </tr>
            """
        
        # 人口
        if village.get('population'):
            html += f"""
                <tr>
                    <td style="padding: 5px 0; border-bottom: 1px solid #eee;"><strong>人口:</strong></td>
                    <td style="padding: 5px 0; border-bottom: 1px solid #eee; color: #666;">
                        {village['population']:,}人
                    </td>
                </tr>
            """
        else:
            html += f"""
                <tr>
                    <td style="padding: 5px 0; border-bottom: 1px solid #eee;"><strong>人口:</strong></td>
                    <td style="padding: 5px 0; border-bottom: 1px solid #eee; color: #999;">
                        未知
                    </td>
                </tr>
            """
        
        # 祖源地
        if village.get('origin_location'):
            html += f"""
                <tr>
                    <td style="padding: 5px 0; border-bottom: 1px solid #eee;"><strong>祖源地:</strong></td>
                    <td style="padding: 5px 0; border-bottom: 1px solid #eee; color: #666;">
                        {village['origin_location']}
                    </td>
                </tr>
            """
        
        # 介绍
        if village.get('introduction'):
            html += f"""
                <tr>
                    <td colspan="2" style="padding: 10px 0 5px 0; border-bottom: 1px solid #eee;">
                        <strong>介绍:</strong>
                    </td>
                </tr>
                <tr>
                    <td colspan="2" style="padding: 5px 0; color: #666; line-height: 1.5;">
                        {village['introduction']}
                    </td>
                </tr>
            """
        
        html += """
            </table>
        </div>
        """
        return html
    
    def open_map_in_browser(self):
        """在浏览器中打开地图"""
        map_file = self.create_map()
        if map_file and os.path.exists(map_file):
            # 使用绝对路径
            absolute_path = os.path.abspath(map_file)
            webbrowser.open(f"file://{absolute_path}")
            print(f"已在浏览器中打开地图: {absolute_path}")
        else:
            print("无法打开地图文件")
    
    def get_statistics(self):
        """获取村落统计信息"""
        stats = {
            'total': len(self.villages),
            'with_population': len([v for v in self.villages if v.get('population')]),
            'with_introduction': len([v for v in self.villages if v.get('introduction')]),
            'with_image': len([v for v in self.villages if v.get('image_url')]),
            'total_population': sum(v.get('population', 0) for v in self.villages)
        }
        return stats


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='族谱村落位置地图工具')
    parser.add_argument('-d', '--database', default='韦氏山涛_v2.db', 
                       help='数据库文件路径 (默认: 韦氏山涛_v2.db)')
    parser.add_argument('-o', '--output', default='village_map.html',
                       help='输出HTML文件路径 (默认: village_map.html)')
    parser.add_argument('--open', action='store_true',
                       help='在浏览器中自动打开地图')
    parser.add_argument('--style', choices=['OpenStreetMap', 'CartoDB positron', 'CartoDB dark_matter'],
                       default='OpenStreetMap', help='地图样式 (默认: OpenStreetMap)')
    
    args = parser.parse_args()
    
    # 检查文件是否存在
    if not os.path.exists(args.database):
        print(f"错误: 数据库文件不存在: {args.database}")
        return 1
    
    # 创建查看器
    viewer = VillageMapViewer(args.database)
    
    # 加载数据
    villages = viewer.load_villages()
    
    if not villages:
        print("没有找到有位置信息的村落数据")
        return 1
    
    # 显示统计信息
    stats = viewer.get_statistics()
    print("\n村落统计信息:")
    print(f"  总村落数: {stats['total']}")
    print(f"  有人口数据: {stats['with_population']}")
    print(f"  有介绍: {stats['with_introduction']}")
    print(f"  有图片: {stats['with_image']}")
    print(f"  总人口: {stats['total_population']:,}人")
    
    # 创建地图
    print("\n正在创建地图...")
    viewer.create_map(output_file=args.output, map_style=args.style)
    
    # 如果指定了--open选项，自动打开浏览器
    if args.open:
        viewer.open_map_in_browser()
    else:
        print(f"\n提示: 使用 --open 选项可以在浏览器中自动打开地图")
        print(f"或者手动打开文件: {os.path.abspath(args.output)}")
    
    return 0


if __name__ == "__main__":
    exit(main())

